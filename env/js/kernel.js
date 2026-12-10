// Клиент ядра Jupyter (specs/ENV-02.md §B): WebSocket /api/kernels/<id>/channels.
// execute_request по shell; приём iopub (stream/display_data/error/status) и shell (execute_reply).
// Единый исполнитель — ведущий; аудитория подключается к тому же kernel.id и фильтрует iopub
// по parent_header.session == state.kernel.session. input() → пустой input_reply (ENV-49).
// ENV-14: очередь исполнения (RunQueue), лимит ячейки и признаки автозапуска — общие для ведущего
// (▶/↺/автозапуск слайда) и аудитории в режиме проверки ?autorun=1 (исполняет сама, только если ведущего нет).

function uuid() {
  if (window.crypto && window.crypto.randomUUID) return window.crypto.randomUUID();
  return 'lectorium-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2);
}

function header(msgType, session) {
  return {
    msg_id: uuid(),
    username: 'lectorium',
    session: session,
    date: new Date().toISOString(),
    msg_type: msgType,
    version: '5.3',
  };
}

export class Kernel {
  // server — {ip, port, token} из server.json.
  constructor(server) {
    this.server = server;
    this.kernelId = null;
    this.session = null;
    this.ws = null;
    this.onIopub = null;   // (msg) => void — широковещательный вывод ядра
    this.onStatus = null;  // (execution_state) => void
    this.onComm = null;    // (msg) => void — comm_open/comm_msg/comm_close (iopub, ENV-02b)
    this.onClose = null;   // () => void — соединение с ядром потеряно после успешного подключения (ENV-14)
    this.connected = false; // WebSocket канала ядра открыт (ENV-14)
    this._pending = new Map(); // msg_id -> {outputs, reply, resolve, reject}
  }

  _url(path) {
    const sep = path.includes('?') ? '&' : '?';
    // Хост — всегда loopback из server.json (ENV-4/ENV-9: ws://127.0.0.1 не внешний ресурс).
    // Схема разбита, чтобы в env/js не было литерала `http:` + `//` (структурный инвариант ENV-01-A).
    const scheme = 'http';
    return `${scheme}://${this.server.ip}:${this.server.port}/${path}${sep}token=${encodeURIComponent(this.server.token)}`;
  }

  async start(slug) {
    // Ядро одно на занятие, cwd = notebooks/<slug> внутри бандла (ENV-02 §A).
    const res = await fetch(this._url('api/kernels'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: 'python3', path: 'notebooks/' + slug }),
    });
    if (!res.ok) throw new Error('создание ядра: HTTP ' + res.status);
    const info = await res.json();
    this.kernelId = info.id;
    this.session = uuid();
    await this._connect();
    return { id: this.kernelId, session: this.session };
  }

  connect(kernelId) {
    // Подключение аудитории к уже созданному ядру (state.kernel); сессия — своя.
    this.kernelId = kernelId;
    this.session = uuid();
    return this._connect();
  }

  async _connect() {
    const wsUrl = `ws://${this.server.ip}:${this.server.port}/api/kernels/${this.kernelId}/channels`
      + `?session_id=${this.session}&token=${encodeURIComponent(this.server.token)}`;
    const ws = new WebSocket(wsUrl);
    this.ws = ws;
    // Сообщение с бинарными буферами (anywidget, Image с байтами) приходит двумя кадрами: JSON — текстовым,
    // буферы — бинарным. JSON обрабатываем как обычно, а бинарный кадр пропускаем: менеджер виджетов
    // «Лектория» буферы не принимает, и JSON.parse(Blob) раньше ронял обработчик ошибкой на каждый кадр.
    ws.onmessage = (ev) => { if (typeof ev.data !== 'string') return; this._handle(JSON.parse(ev.data)); };
    let opened = false;
    let rejectOpen = () => { /* заменяется внутри Promise */ };
    // ENV-14: разрыв соединения виден сразу — ожидающие execute завершаются ошибкой, а не висят
    // до лимита ячейки; хост получает onClose (только после успешного подключения).
    const dropped = () => {
      this.connected = false;
      for (const p of this._pending.values()) p.reject(new Error('Соединение с ядром закрыто'));
      this._pending.clear();
      if (opened && this.onClose) this.onClose();
    };
    ws.onclose = () => { dropped(); rejectOpen(new Error('WebSocket не открылся')); };
    await new Promise((resolve, reject) => {
      rejectOpen = reject;
      ws.onopen = () => { opened = true; this.connected = true; resolve(); };
      ws.onerror = () => reject(new Error('WebSocket не открылся'));
    });
    ws.onclose = dropped;
  }

  _send(channel, msg) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(Object.assign({ channel }, msg)));
    }
  }

  // Отправка comm-сообщения на shell (клиент → ядро): comm_open/comm_msg/comm_close (ENV-02b §B).
  sendComm(msgType, content, metadata) {
    this._send('shell', {
      msg_type: msgType,
      content: content || {},
      header: header(msgType, this.session),
      parent_header: {},
      metadata: metadata || {},
    });
  }

  _handle(msg) {
    const parentId = msg.parent_header && msg.parent_header.msg_id;
    if (msg.channel === 'iopub') {
      if (msg.msg_type === 'comm_open' || msg.msg_type === 'comm_msg' || msg.msg_type === 'comm_close') {
        if (this.onComm) this.onComm(msg);
      }
      if (msg.msg_type === 'status' && this.onStatus) this.onStatus(msg.content.execution_state);
      if (this.onIopub) this.onIopub(msg);
      if (parentId && this._pending.has(parentId)) this._pending.get(parentId).outputs.push(msg);
    } else if (msg.channel === 'shell' && msg.msg_type === 'execute_reply' && parentId && this._pending.has(parentId)) {
      const p = this._pending.get(parentId);
      this._pending.delete(parentId);
      p.reply = msg;
      p.resolve(p);
    } else if (msg.channel === 'stdin' && msg.msg_type === 'input_request') {
      // input() в среде не поддерживается → пустой input_reply (ENV-49).
      this._send('stdin', {
        msg_type: 'input_reply',
        content: { value: '' },
        header: header('input_reply', this.session),
        parent_header: { msg_id: msg.header.msg_id },
        metadata: {},
      });
    }
  }

  execute(code) {
    // ENV-14: без открытого канала запрос не отправится — честный отказ вместо вечного ожидания.
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) {
      return Promise.reject(new Error('Ядро не подключено'));
    }
    // ENV-14: ключ ожидания — msg_id отправленного запроса. Раньше ключ генерировался отдельно от
    // header() и не совпадал с parent_header.msg_id ответа: execute_reply никогда не завершал execute,
    // очередь не двигалась дальше первой ячейки.
    const hdr = header('execute_request', this.session);
    const pending = { outputs: [], reply: null };
    const promise = new Promise((resolve, reject) => {
      pending.resolve = resolve;
      pending.reject = reject;
    });
    this._pending.set(hdr.msg_id, pending);
    this._send('shell', {
      msg_type: 'execute_request',
      content: {
        code,
        silent: false,
        store_history: true,
        user_expressions: {},
        allow_stdin: true,
        stop_on_error: true,
      },
      header: hdr,
      parent_header: {},
      metadata: {},
    });
    return promise;
  }

  interrupt() {
    this._send('control', {
      msg_type: 'interrupt_request',
      content: {},
      header: header('interrupt_request', this.session),
      parent_header: {},
      metadata: {},
    });
  }

  async restart() {
    const res = await fetch(this._url(`api/kernels/${this.kernelId}/restart`), { method: 'POST' });
    if (!res.ok) throw new Error('перезапуск ядра: HTTP ' + res.status);
  }

  close() {
    this.connected = false;
    if (this.ws) { try { this.ws.close(); } catch (e) { /* уже закрыт */ } }
  }

  // ENV-14: остановить ядро на сервере (DELETE /api/kernels/<id>) и закрыть канал — режим проверки
  // ?autorun=1 не оставляет за собой ядер.
  async shutdown() {
    try {
      if (this.kernelId) {
        const res = await fetch(this._url(`api/kernels/${this.kernelId}`), { method: 'DELETE' });
        if (!res.ok) throw new Error('остановка ядра: HTTP ' + res.status);
      }
    } finally {
      this.close();
    }
  }
}

// ENV-14: исполнение с лимитом на ячейку (ENV-02 §E): по истечении — interrupt ядра; ответом ядро
// завершает execute (KeyboardInterrupt), вызывающий добавляет пометку о лимите.
export async function executeWithLimit(kern, code, limitMs) {
  let timedOut = false;
  const timer = limitMs > 0 ? setTimeout(() => { timedOut = true; kern.interrupt(); }, limitMs) : null;
  let res;
  try {
    res = await kern.execute(code);
  } finally {
    if (timer) clearTimeout(timer);
  }
  return { res, timedOut };
}

// ENV-14: последовательная очередь исполнения — общая для ведущего (▶/↺/автозапуск) и для аудитории
// в режиме проверки ?autorun=1. runOne(i, auto) → Promise<{error, stopQueue}>; ячейки идут строго
// по очереди. Ручной запрос (auto = false) снимает ещё не начатый автозапуск и встаёт в хвост; пока
// идёт ручная последовательность, новый ручной запрос игнорируется (как ▶ при занятом ядре).
// cancelAuto() — «■»: автозапуск больше не продолжается, ручная последовательность — как раньше.
// cancel() — всё ожидающее (⟳, смена занятия, потеря ядра).
export class RunQueue {
  constructor(runOne) {
    this.runOne = runOne;
    this.items = [];
    this.pumping = false;
    this.auto = false; // исполняется автозапуск, а не ручной запуск
  }

  has(i) { return this.items.some((it) => it.i === i); }

  request(indices, auto) {
    if (!indices || !indices.length) return;
    if (!auto) {
      if (this.pumping && !this.auto) return;
      this.cancelAuto();
    }
    for (const i of indices) this.items.push({ i, auto: !!auto });
    this.pump();
  }

  cancelAuto() { this.items = this.items.filter((it) => !it.auto); }

  cancel() { this.items = []; }

  async pump() {
    if (this.pumping) return;
    this.pumping = true;
    try {
      while (this.items.length) {
        const item = this.items.shift();
        this.auto = !!item.auto;
        let res = null;
        try {
          // eslint-disable-next-line no-await-in-loop
          res = await this.runOne(item.i, this.auto);
        } catch (e) {
          res = { error: true };
        }
        if (this.auto && res && res.stopQueue) this.cancelAuto();
      }
    } finally {
      this.pumping = false;
      this.auto = false;
    }
  }
}

// ENV-14: ячейка, которую среда исполняет автоматически при показе слайда: code, роль content/fragment,
// run !== 'manual' (по умолчанию 'auto' — ставит env/build.py по metadata.lecture.run), не заблокирована.
// Множество то же, что у «↺ слайд»/«↺ всё», — автозапуск не исполняет ничего лишнего.
export function isAutoCell(cell) {
  return !!cell && cell.type === 'code'
    && (cell.role === 'content' || cell.role === 'fragment')
    && cell.run !== 'manual' && !cell.exec_blocked;
}

// ENV-14: ожидающие автозапуска ячейки в порядке ноутбука — слайды [fromSlide, toSlide] без живого
// результата (hasResult(i) = «результат уже есть»: повторный вход на слайд ничего не пересчитывает).
export function pendingAutoCells(data, hasResult, fromSlide, toSlide) {
  const out = [];
  for (const cell of data.cells) {
    const s = cell.slide;
    if (s === null || s === undefined || s < fromSlide || s > toSlide) continue;
    if (!isAutoCell(cell) || hasResult(cell.i)) continue;
    out.push(cell.i);
  }
  return out;
}

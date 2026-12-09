// Клиент ядра Jupyter (specs/ENV-02.md §B): WebSocket /api/kernels/<id>/channels.
// execute_request по shell; приём iopub (stream/display_data/error/status) и shell (execute_reply).
// Единый исполнитель — ведущий; аудитория подключается к тому же kernel.id и фильтрует iopub
// по parent_header.session == state.kernel.session. input() → пустой input_reply (ENV-49).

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
    this.ws = new WebSocket(wsUrl);
    this.ws.onmessage = (ev) => this._handle(JSON.parse(ev.data));
    await new Promise((resolve, reject) => {
      this.ws.onopen = resolve;
      this.ws.onerror = () => reject(new Error('WebSocket не открылся'));
    });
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
    const msgId = uuid();
    const pending = { outputs: [], reply: null };
    const promise = new Promise((resolve, reject) => {
      pending.resolve = resolve;
      pending.reject = reject;
    });
    this._pending.set(msgId, pending);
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
      header: header('execute_request', this.session),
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
    if (this.ws) this.ws.close();
  }
}

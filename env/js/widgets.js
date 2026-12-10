// Менеджер ipywidgets в «Лектории» (specs/ENV-02.md §D, ENV-02b).
// Comm-транспорт — через kernel.js (shell исходящие comm_open/comm_msg/comm_close,
// iopub входящие). Менеджер — ManagerBase из AMD-бандла vendor/jupyter/jupyter-widgets.js
// (@jupyter-widgets/base@6.0.12 + base-manager@1.0.13 + controls@5.0.13 + output@6.0.12
// + @lumino/*). Виджеты рендерятся живыми и синхронизируются между окнами через comm
// (широковещание iopub — ENV-47b). Output-виджет рисует выводы через renderOutputs.

import { renderOutputs } from './render.js';

const AMD_PATH = 'vendor/jupyter/jupyter-widgets';
const IPY_MODEL = 'IPY_MODEL_';

// id модели виджета: в @jupyter-widgets/base@6 это свойство model_id (свойства id у модели нет —
// проверено по бандлу: `this.model_id = t.model_id`; сверка по `model.id` всегда была ложной).
function modelIdOf(view) {
  const m = view && view.model;
  return m ? (m.model_id || m.id || (m.comm && m.comm.comm_id) || null) : null;
}

function uuid() {
  if (window.crypto && window.crypto.randomUUID) return window.crypto.randomUUID();
  return 'lectorium-widget-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2);
}

let _modPromise = null;
function loadMod() {
  if (!_modPromise) {
    _modPromise = new Promise((resolve, reject) => {
      window.requirejs([AMD_PATH], (mod) => resolve(mod), reject);
    });
  }
  return _modPromise;
}

// IClassicComm поверх Kernel (spec ENV-02 §B: comm_* к ядру по shell).
class Comm {
  constructor(runtime, commId, targetName) {
    this.runtime = runtime;
    this.comm_id = commId;
    this.target_name = targetName;
    this._msgCbs = [];
    this._closeCbs = [];
  }

  open(data, callbacks, metadata, buffers) {
    const msgId = uuid();
    this.runtime._sendComm('comm_open', this.comm_id, this.target_name, data || {}, metadata || {});
    return msgId;
  }

  send(data, callbacks, metadata, buffers) {
    const msgId = uuid();
    this.runtime._sendComm('comm_msg', this.comm_id, this.target_name, data || {}, metadata || {});
    // Запомнить msg_id этого comm_msg: ответ ядра (пересчёт interact) придёт
    // iopub-выводами с parent_header.msg_id == msgId (ENV-17, синхронизация окон).
    this.runtime._onBrowserCommMsg(msgId, this.comm_id);
    return msgId;
  }

  close(data, callbacks, metadata, buffers) {
    this.runtime._sendComm('comm_close', this.comm_id, this.target_name, data || {}, metadata || {});
    return uuid();
  }

  on_msg(cb) { this._msgCbs.push(cb); }
  on_close(cb) { this._closeCbs.push(cb); }

  _handleMsg(msg) {
    for (const cb of this._msgCbs) { try { cb(msg); } catch (e) { /* не ломать рендер */ } }
  }

  _handleClose(msg) {
    for (const cb of this._closeCbs) { try { cb(msg); } catch (e) { /* ignore */ } }
  }
}

export class WidgetRuntime {
  // kernel — Kernel; host — {currentCell(), onWidgetOutput(cell,msg), onWidgetClear(cell)}.
  constructor(kernel, host) {
    this.kernel = kernel;
    this.host = host || {};
    this.comms = new Map();        // comm_id -> Comm
    this.modelToCell = new Map();  // model_id -> cell index
    this.msgIdToCell = new Map();  // comm_msg msg_id (браузер) -> cell index
    this.known = new Set();        // model_id зарегистрированных моделей (ENV-14: сохранённый widget-view мёртв)
    this.views = new Map();        // cell index -> [view] — виды ячейки: повторно используются, а не плодятся (ENV-14)
    this.creating = new Map();     // "<ячейка>|<модель>" -> Promise<view> — вид этой модели уже создаётся
    this.ready = null;
    this.manager = null;
  }

  init() {
    if (this.ready) return this.ready;
    this.ready = this._init();
    return this.ready;
  }

  async _init() {
    const mod = await loadMod();
    const { base, controls, output, ManagerBase } = mod;
    const Self = this;

    // Output-виджет: рендерим outputs через renderOutputs (PNG/HTML/plotly/текст).
    // @jupyter-widgets/output@6.0.12 сам OutputView не рисует (пустой).
    const OutputView = class LectoriumOutputView extends base.DOMWidgetView {
      render() {
        this.el.classList.add('jupyter-widgets-output-area');
        this.box = document.createElement('div');
        this.box.className = 'outputs';
        this.el.appendChild(this.box);
        this._render(this.model.get('outputs') || []);
        this.listenTo(this.model, 'change:outputs', () => this._render(this.model.get('outputs') || []));
      }
      _render(list) {
        this.box.textContent = '';
        renderOutputs(this.box, list || []);
      }
    };

    const Manager = class LectoriumWidgetManager extends ManagerBase {
      loadClass(className, moduleName, moduleVersion) {
        if (moduleName === '@jupyter-widgets/output' && className === 'OutputView') {
          return Promise.resolve(OutputView);
        }
        let ns = null;
        if (moduleName === '@jupyter-widgets/base') ns = base;
        else if (moduleName === '@jupyter-widgets/controls') ns = controls;
        else if (moduleName === '@jupyter-widgets/output') ns = output;
        return Promise.resolve(ns ? ns[className] : undefined);
      }

      _create_comm(targetName, modelId, data, metadata, buffers) {
        const id = modelId || uuid();
        const comm = new Comm(Self, id, targetName);
        Self.comms.set(id, comm);
        if (data) comm.open(data, undefined, metadata, buffers);
        return Promise.resolve(comm);
      }

      _get_comm_info() {
        // Состояние виджетов не восстанавливаем: виджеты создаются исполнением ячеек.
        return Promise.resolve({});
      }

      register_model(modelId, modelPromise) {
        super.register_model(modelId, modelPromise);
        Self.known.add(modelId);
        modelPromise.then((model) => {
          // Для Output-виджета: msg_id → ячейка (пересчёт interact, ENV-17).
          if (model.get('_model_name') === 'OutputModel') {
            const track = () => {
              const cell = Self.modelToCell.get(modelId);
              const mid = model.get('msg_id');
              if (mid && cell !== null && cell !== undefined) Self.msgIdToCell.set(mid, cell);
            };
            track();
            model.on('change:msg_id', track);
          }
        }).catch(() => { /* ignore */ });
      }
    };

    this.manager = new Manager();
    this.kernel.onComm = (msg) => this._handleComm(msg);

    // @jupyter-widgets/base@6.0.12: DOMWidgetView.remove() уничтожает Lumino-обёртку вида, а запланированные
    // ею до снятия сообщения (FitRequest/UpdateRequest) на следующем кадре падают с TypeError
    // «reading 'processLuminoMessage'» — по ошибке в консоли на каждый вложенный вид. Снятая обёртка
    // сообщений больше не получает.
    for (const Cls of [base.JupyterPhosphorWidget, base.JupyterLuminoWidget]) {
      const orig = Cls.prototype.processMessage;
      Cls.prototype.processMessage = function (msg) {
        if (this.isDisposed) return;
        orig.call(this, msg);
      };
    }
  }

  _sendComm(msgType, commId, targetName, data, metadata) {
    this.kernel.sendComm(msgType, { comm_id: commId, target_name: targetName, data }, metadata);
  }

  _handleComm(msg) {
    const content = msg.content || {};
    const commId = content.comm_id;
    if (!commId) return;
    if (msg.msg_type === 'comm_open') {
      const comm = new Comm(this, commId, content.target_name || 'jupyter.widget');
      this.comms.set(commId, comm);
      const cell = (this.host.currentCell && this.host.currentCell()) || null;
      if (cell !== null && cell !== undefined) this.modelToCell.set(commId, cell);
      this.manager.handle_comm_open(comm, msg).catch(() => { /* ignore */ });
    } else if (msg.msg_type === 'comm_msg') {
      const comm = this.comms.get(commId);
      if (comm) comm._handleMsg(msg);
    } else if (msg.msg_type === 'comm_close') {
      const comm = this.comms.get(commId);
      if (comm) { comm._handleClose(msg); this.comms.delete(commId); }
      this.known.delete(commId); // у ipywidgets model_id совпадает с comm_id
      this.dropViewsOf(commId);  // модель закрыта — её виды больше не показываются
    }
  }

  // ENV-14: модель с таким id зарегистрирована в этом окне — сохранённый widget-view без модели
  // остаётся заглушкой ENV-13, а не «Виджет не отобразился».
  hasModel(modelId) {
    return !!this.manager && this.known.has(modelId);
  }

  // ENV-14: ⟳ ядра / новое ядро — прежних моделей и видов больше нет.
  reset() {
    this.dropViewsOf(); // все виды всех ячеек
    this.creating.clear();
    this.known.clear();
    this.modelToCell.clear();
    this.msgIdToCell.clear();
    this.comms.clear();
  }

  // Снять виды модели modelId среди видов ячейки cellKey (без аргументов — все). Вид — DOMWidgetView:
  // remove() снимает узел и слушатели модели.
  dropViewsOf(modelId, cellKey) {
    for (const key of Array.from(this.views.keys())) {
      if (cellKey !== undefined && cellKey !== null && key !== cellKey) continue;
      const views = this.views.get(key) || [];
      const keep = [];
      for (const v of views) {
        const own = modelId === undefined || modelId === null || modelIdOf(v) === modelId;
        if (own) { try { v.remove(); } catch (e) { /* вид уже снят */ } } else keep.push(v);
      }
      if (keep.length) this.views.set(key, keep); else this.views.delete(key);
    }
  }

  _onBrowserCommMsg(msgId, commId) {
    const cell = this.modelToCell.get(commId);
    if (cell !== null && cell !== undefined) this.msgIdToCell.set(msgId, cell);
  }

  // Ячейка, которой принадлежит iopub-вывод с parent = comm_msg (пересчёт interact): Output-виджет помечен
  // msg_id этого comm_msg. null — сообщение к виджетам этого окна не относится: чужая сессия на том же ядре
  // (второй ведущий, Jupyter-UI) или вывод исполнения ячейки.
  widgetCellFor(msg) {
    const parent = msg.parent_header || {};
    const parentId = parent.msg_id;
    if (!parentId) return null;
    const cell = this.msgIdToCell.get(parentId);
    if (cell === null || cell === undefined) return null;
    if (this.host.acceptSession && !this.host.acceptSession(parent.session)) return null;
    return cell;
  }

  // iopub-вывод (stream/display_data/clear_output) с parent = comm_msg → хосту для ячейки виджета.
  // ENV-14: возвращает true, когда сообщение отнесено к виджету и передано хосту, — вызывающий не должен
  // добавлять его в выводы ячейки вторично (аудитория дублировала вывод interact-ячейки: при первом вызове
  // функции Output-виджет помечен msg_id самого execute_request).
  handleIopubOutput(msg) {
    const cell = this.widgetCellFor(msg);
    if (cell === null) return false;
    if (msg.msg_type === 'stream' || msg.msg_type === 'display_data'
        || msg.msg_type === 'execute_result' || msg.msg_type === 'error') {
      if (this.host.onWidgetOutput) { this.host.onWidgetOutput(cell, msg); return true; }
    } else if (msg.msg_type === 'clear_output') {
      if (this.host.onWidgetClear) { this.host.onWidgetClear(cell); return true; }
    }
    return false;
  }

  // Рекурсивно связать model_id и его children с ячейкой (ENV-17: пересчёт interact).
  async _markTree(modelId, cell) {
    if (cell === null || cell === undefined) return;
    this.modelToCell.set(modelId, cell);
    try {
      const model = await this.manager.get_model(modelId);
      const children = model.get('children');
      if (Array.isArray(children)) {
        for (const c of children) {
          if (typeof c === 'string' && c.indexOf(IPY_MODEL) === 0) {
            await this._markTree(c.slice(IPY_MODEL.length), cell);
          }
        }
      }
    } catch (e) { /* ignore */ }
  }

  // display_data application/vnd.jupyter.widget-view+json → живой виджет.
  displayWidget(modelId, el, cellIndex) {
    if (!this.manager) return Promise.resolve(null);
    const key = cellIndex === null || cellIndex === undefined ? modelId : cellIndex;
    this._markTree(modelId, cellIndex);
    // ENV-14: вид этой модели уже показан — в новый контейнер ставится тот же вид. Сцена перерисована
    // (навигация, очередь, тема), а состояние, фокус на ползунке и начатое перетаскивание не сбрасываются.
    const current = (this.views.get(key) || []).find((v) => modelIdOf(v) === modelId);
    if (current && this.known.has(modelId)) {
      el.appendChild(current.el);
      return Promise.resolve(current);
    }
    const creatingKey = key + '|' + modelId;
    // Параллельные перерисовки до появления вида ждут один create_view: иначе плодились виды, которые тут же
    // снимались.
    if (!this.creating.has(creatingKey)) {
      const p = this.manager.get_model(modelId)
        .then((model) => this.manager.create_view(model))
        .then((view) => {
          // виды ячейки от прежних моделей, которых на сцене уже нет, снимаем — слушатели не копятся
          for (const v of (this.views.get(key) || [])) {
            if (v !== view && !v.el.isConnected) { try { v.remove(); } catch (e) { /* ignore */ } }
          }
          this.views.set(key, (this.views.get(key) || []).filter((v) => v !== view && v.el.isConnected).concat([view]));
          return view;
        });
      this.creating.set(creatingKey, p);
      const done = () => { if (this.creating.get(creatingKey) === p) this.creating.delete(creatingKey); };
      p.then(done, done);
    }
    return this.creating.get(creatingKey).then((view) => {
      el.appendChild(view.el);
      return view;
    }, (e) => {
      el.textContent = 'Виджет не отобразился: ' + (e && e.message ? e.message : String(e));
      return null;
    });
  }
}

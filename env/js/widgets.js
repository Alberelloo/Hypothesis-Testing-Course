// Менеджер ipywidgets в «Лектории» (specs/ENV-02.md §D, ENV-02b).
// Comm-транспорт — через kernel.js (shell исходящие comm_open/comm_msg/comm_close,
// iopub входящие). Менеджер — ManagerBase из AMD-бандла vendor/jupyter/jupyter-widgets.js
// (@jupyter-widgets/base@6.0.12 + base-manager@1.0.13 + controls@5.0.13 + output@6.0.12
// + @lumino/*). Виджеты рендерятся живыми и синхронизируются между окнами через comm
// (широковещание iopub — ENV-47b). Output-виджет рисует выводы через renderOutputs.

import { renderOutputs } from './render.js';

const AMD_PATH = 'vendor/jupyter/jupyter-widgets';
const IPY_MODEL = 'IPY_MODEL_';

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
    }
  }

  _onBrowserCommMsg(msgId, commId) {
    const cell = this.modelToCell.get(commId);
    if (cell !== null && cell !== undefined) this.msgIdToCell.set(msgId, cell);
  }

  // iopub-вывод (stream/display_data/clear_output) с parent = comm_msg → ячейка виджета.
  handleIopubOutput(msg) {
    const parent = msg.parent_header || {};
    const parentId = parent.msg_id;
    if (!parentId) return;
    const cell = this.msgIdToCell.get(parentId);
    if (cell === null || cell === undefined) return;
    if (msg.msg_type === 'stream' || msg.msg_type === 'display_data'
        || msg.msg_type === 'execute_result' || msg.msg_type === 'error') {
      if (this.host.onWidgetOutput) this.host.onWidgetOutput(cell, msg);
    } else if (msg.msg_type === 'clear_output') {
      if (this.host.onWidgetClear) this.host.onWidgetClear(cell);
    }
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
    if (!this.manager) return;
    this._markTree(modelId, cellIndex);
    this.manager.get_model(modelId).then((model) =>
      this.manager.create_view(model).then((view) => {
        el.appendChild(view.el);
        return view;
      })
    ).catch((e) => {
      el.textContent = 'Виджет не отобразился: ' + (e && e.message ? e.message : String(e));
    });
  }
}

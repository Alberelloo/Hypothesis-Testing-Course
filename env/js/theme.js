// Тема среды (ENV-10): «светлая / тёмная / как в системе».
//
// Предпочтение — localStorage['lectorium.theme.v1'] ('light'|'dark'|'system'), по умолчанию
// 'system'. Разрешённое значение применяется как data-theme="light|dark" на <html>; 'system'
// резолвится в текущую prefers-color-scheme и следит за её сменой. Кнопки .theme-toggle
// (статические, во всех четырёх страницах) переключают по кругу light → dark → system.
//
// Синхронизация окон — BroadcastChannel('lectorium.theme.v1') + событие storage ключа
// 'lectorium.theme.v1' (тот же приём, что в store.js для состояния слайда). Переключение не
// перезагружает страницу: только data-theme + перерисовка (подписчики).

const KEY = 'lectorium.theme.v1';
const CHANNEL = 'lectorium.theme.v1';
const ORDER = ['light', 'dark', 'system'];
const LABELS = { light: '☀', dark: '☾', system: '◐' };
const TITLES = {
  light: 'Тема: светлая (нажмите — тёмная)',
  dark: 'Тема: тёмная (нажмите — как в системе)',
  system: 'Тема: как в системе (нажмите — светлая)',
};

function valid(p) {
  return ORDER.indexOf(p) >= 0 ? p : 'system';
}

export function storedTheme() {
  try {
    return valid(localStorage.getItem(KEY));
  } catch (e) {
    return 'system';
  }
}

export function systemDark() {
  return window.matchMedia('(prefers-color-scheme: dark)').matches;
}

// Разрешённая тема ('light'|'dark') с учётом предпочтения и ОС.
export function resolvedTheme(pref) {
  const p = pref === undefined ? storedTheme() : valid(pref);
  return p === 'system' ? (systemDark() ? 'dark' : 'light') : p;
}

let channel = null;
try { channel = new BroadcastChannel(CHANNEL); } catch (e) { channel = null; }

const listeners = [];

export function subscribe(fn) {
  listeners.push(fn);
  return () => { const i = listeners.indexOf(fn); if (i >= 0) listeners.splice(i, 1); };
}

function notify() {
  const resolved = resolvedTheme();
  for (const btn of document.querySelectorAll('.theme-toggle')) refreshButton(btn);
  for (const fn of listeners) fn(resolved);
}

export function applyTheme(pref) {
  const p = pref === undefined ? storedTheme() : valid(pref);
  const resolved = resolvedTheme(p);
  const root = document.documentElement;
  root.setAttribute('data-theme', resolved);
  root.style.colorScheme = resolved;
  return resolved;
}

export function setTheme(pref) {
  const p = valid(pref);
  try { localStorage.setItem(KEY, p); } catch (e) { /* приватный режим */ }
  const resolved = applyTheme(p);
  if (channel) { try { channel.postMessage({ theme: p }); } catch (e) {} }
  notify();
  return resolved;
}

export function cycleTheme() {
  const cur = storedTheme();
  const next = ORDER[(ORDER.indexOf(cur) + 1) % ORDER.length];
  return setTheme(next);
}

function refreshButton(btn) {
  const pref = storedTheme();
  btn.textContent = LABELS[pref] || LABELS.system;
  btn.title = TITLES[pref] || TITLES.system;
  btn.setAttribute('aria-label', TITLES[pref] || TITLES.system);
  btn.setAttribute('data-theme-pref', pref);
}

function bindButtons() {
  for (const btn of document.querySelectorAll('.theme-toggle')) {
    btn.addEventListener('click', () => { cycleTheme(); });
  }
}

// Применяет сохранённое/системное значение и подвязывает статические кнопки.
// Параметр URL ?theme=light|dark|system действует как разовый выбор (дип-ссылка/скриншоты):
// сохраняет предпочтение и применяет его, не перезагружая страницу.
export function initTheme() {
  const urlTheme = new URLSearchParams(location.search).get('theme');
  if (urlTheme && ORDER.indexOf(urlTheme) >= 0) {
    try { localStorage.setItem(KEY, urlTheme); } catch (e) { /* приватный режим */ }
  }
  const resolved = applyTheme();
  bindButtons();
  notify();
  return resolved;
}

if (channel) {
  channel.onmessage = (ev) => {
    const msg = ev.data || {};
    if (typeof msg.theme === 'string' && ORDER.indexOf(msg.theme) >= 0) {
      applyTheme(msg.theme);
      notify();
    }
  };
}

window.addEventListener('storage', (ev) => {
  if (ev.key === KEY && ev.newValue && ORDER.indexOf(ev.newValue) >= 0) {
    applyTheme(ev.newValue);
    notify();
  }
});

// «Как в системе» следует за сменой prefers-color-scheme.
const mq = window.matchMedia('(prefers-color-scheme: dark)');
const onSchemeChange = () => {
  if (storedTheme() === 'system') {
    applyTheme('system');
    notify();
  }
};
if (mq.addEventListener) mq.addEventListener('change', onSchemeChange);
else if (mq.addListener) mq.addListener(onSchemeChange);

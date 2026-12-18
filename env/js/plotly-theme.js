// Тема plotly (ENV-06 G.1): перерисовка в теме среды. Ключи закрыты; значения — те же
// литералы в нижнем регистре, что в блоках :root файла css/app.css. Ахроматические цвета
// (чёрный в обеих темах, белый — только в тёмной) заменяются на цвет текста.

// @tokens:begin
export const PLOTLY_THEME_LIGHT = {
  paper_bgcolor: 'rgba(0,0,0,0)',
  plot_bgcolor: 'rgba(0,0,0,0)',
  font: { color: '#1a1d21', family: '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif', size: 13 },
  annotationdefaults: { arrowcolor: '#5c6470' },
  hoverlabel: { bgcolor: '#ffffff', font: { color: '#1a1d21' } },
  shapedefaults: { line: { color: '#5c6470' } },
  xaxis: {
    gridcolor: '#e3e6ea',
    zerolinecolor: '#5c6470',
    linecolor: '#5c6470',
    tickfont: { color: '#5c6470' },
    title: { font: { color: '#1a1d21' } },
  },
  yaxis: {
    gridcolor: '#e3e6ea',
    zerolinecolor: '#5c6470',
    linecolor: '#5c6470',
    tickfont: { color: '#5c6470' },
    title: { font: { color: '#1a1d21' } },
  },
  legend: { bgcolor: 'rgba(0,0,0,0)', font: { color: '#1a1d21' } },
};

export const PLOTLY_THEME_DARK = {
  paper_bgcolor: 'rgba(0,0,0,0)',
  plot_bgcolor: 'rgba(0,0,0,0)',
  font: { color: '#e8eaed', family: '"Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif', size: 13 },
  annotationdefaults: { arrowcolor: '#9aa3af' },
  hoverlabel: { bgcolor: '#111418', font: { color: '#e8eaed' } },
  shapedefaults: { line: { color: '#9aa3af' } },
  xaxis: {
    gridcolor: '#2b313a',
    zerolinecolor: '#9aa3af',
    linecolor: '#9aa3af',
    tickfont: { color: '#9aa3af' },
    title: { font: { color: '#e8eaed' } },
  },
  yaxis: {
    gridcolor: '#2b313a',
    zerolinecolor: '#9aa3af',
    linecolor: '#9aa3af',
    tickfont: { color: '#9aa3af' },
    title: { font: { color: '#e8eaed' } },
  },
  legend: { bgcolor: 'rgba(0,0,0,0)', font: { color: '#e8eaed' } },
};

const TEXT_COLOR = { light: '#1a1d21', dark: '#e8eaed' };
// @tokens:end

function isPlainObject(v) {
  return v !== null && typeof v === 'object' && !Array.isArray(v);
}

function deepMerge(target, source) {
  if (!isPlainObject(target) || !isPlainObject(source)) return source;
  const out = Object.assign({}, target);
  for (const [k, v] of Object.entries(source)) out[k] = deepMerge(out[k], v);
  return out;
}

function normalized(v) {
  return String(v).toLowerCase().replace(/\s+/g, '');
}

const BLACKS = new Set(['black', '#000', '#000000', 'rgb(0,0,0)']);
const WHITES = new Set(['white', '#fff', '#ffffff', 'rgb(255,255,255)']);

function replaceColor(c, text, dark) {
  const n = normalized(c);
  if (BLACKS.has(n)) return text;
  if (dark && WHITES.has(n)) return text;
  return c;
}

function replaceTraces(root, text, dark) {
  const traces = root.data || [];
  for (const tr of traces) {
    if (tr.line && typeof tr.line.color === 'string') tr.line.color = replaceColor(tr.line.color, text, dark);
    if (tr.marker) {
      if (typeof tr.marker.color === 'string') tr.marker.color = replaceColor(tr.marker.color, text, dark);
      if (tr.marker.line && typeof tr.marker.line.color === 'string') {
        tr.marker.line.color = replaceColor(tr.marker.line.color, text, dark);
      }
    }
    if (tr.error_x && typeof tr.error_x.color === 'string') tr.error_x.color = replaceColor(tr.error_x.color, text, dark);
    if (tr.error_y && typeof tr.error_y.color === 'string') tr.error_y.color = replaceColor(tr.error_y.color, text, dark);
  }
}

function replaceLayout(root, text, dark) {
  const layout = root.layout || {};
  if (Array.isArray(layout.annotations)) {
    for (const a of layout.annotations) {
      if (a && a.font && typeof a.font.color === 'string') a.font.color = replaceColor(a.font.color, text, dark);
    }
  }
  if (Array.isArray(layout.shapes)) {
    for (const s of layout.shapes) {
      if (s && s.line && typeof s.line.color === 'string') s.line.color = replaceColor(s.line.color, text, dark);
    }
  }
  if (layout.title && layout.title.font && typeof layout.title.font.color === 'string') {
    layout.title.font.color = replaceColor(layout.title.font.color, text, dark);
  }
}

export function applyPlotlyTheme(spec, dark) {
  const copy = JSON.parse(JSON.stringify(spec));
  const theme = dark ? PLOTLY_THEME_DARK : PLOTLY_THEME_LIGHT;
  const text = TEXT_COLOR[dark ? 'dark' : 'light'];
  const layout = copy.layout || (copy.layout = {});
  const tpl = layout.template || (layout.template = {});
  const tLayout = tpl.layout || (tpl.layout = {});
  for (const [k, v] of Object.entries(theme)) {
    tLayout[k] = deepMerge(tLayout[k], v);
  }
  replaceTraces(copy, text, dark);
  replaceLayout(copy, text, dark);
  return copy;
}

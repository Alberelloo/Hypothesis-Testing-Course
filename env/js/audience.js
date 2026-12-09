// Окно аудитории (specs/ENV-01.md §F): полноэкранный слайд, без меню; fragment по шагу; состояние — из канала.

import { renderSlideCells } from './render.js';
import { state, subscribe, sayHello, restore } from './store.js';

const cache = {};

async function dataFor(slug) {
  if (!cache[slug]) cache[slug] = (await (await fetch('data/' + slug + '.json')).json());
  return cache[slug];
}

let renderSeq = 0;

async function render() {
  const seq = ++renderSeq;
  const s = state.lesson || location.hash.slice(1) || 'l01';
  const data = await dataFor(s);
  if (seq !== renderSeq) return; // устаревший рендер
  const slide = data.slides[state.slide] || data.slides[0] || null;
  const box = document.getElementById('slide');
  box.className = 'slide';
  renderSlideCells(box, data, slide, state.fragment);
}

restore();
subscribe(() => { render(); });
sayHello();
render();

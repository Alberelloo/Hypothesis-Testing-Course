// Оглавление «Лектория» из manifest.json → read.html#<slug>.

async function main() {
  const root = document.getElementById('app');
  const res = await fetch('manifest.json');
  const manifest = await res.json();

  const h1 = document.createElement('h1');
  h1.textContent = manifest.product || 'Лекторий';
  root.appendChild(h1);

  const ul = document.createElement('ul');
  for (const lesson of (manifest.lessons || [])) {
    const li = document.createElement('li');
    const a = document.createElement('a');
    a.href = 'read.html#' + lesson.slug;
    a.textContent = lesson.id + '. ' + lesson.title;
    const kind = document.createElement('span');
    kind.className = 'kind';
    kind.textContent = lesson.kind === 'theory' ? 'лекция' : 'семинар';
    a.appendChild(kind);
    li.appendChild(a);
    ul.appendChild(li);
  }
  root.appendChild(ul);
}

main();

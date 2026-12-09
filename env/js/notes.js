// Заметки ведущего. Единственный модуль, читающий `notes/`; импортируется только presenter.html.

export async function loadNotes(slug) {
  const res = await fetch('notes/' + slug + '.json');
  if (!res.ok) return {};
  const data = await res.json();
  return data.notes || {};
}

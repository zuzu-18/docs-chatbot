const form = document.querySelector('form'), input = document.getElementById('q'), log = document.getElementById('log');
const el = (tag, text, cls = '') => Object.assign(document.createElement(tag), { textContent: text, className: cls });

async function ask(question) {
  const card = el('article', ''), left = el('div', ''), text = el('p', 'Looking through the notes…', 'answer');
  left.append(el('h2', question), text);
  card.append(left);
  log.prepend(card);
  form.querySelector('button').disabled = true;
  try {
    const reply = await fetch('/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question }) });
    // A server error may come back as an HTML page instead of JSON.
    const data = await reply.json().catch(() => null);
    if (data?.answer) text.textContent = data.answer;
    else if (typeof data?.detail === 'string') text.textContent = data.detail;
    else if (reply.status === 422) text.textContent = 'Please ask a question of 3 to 300 characters.';
    else text.textContent = `The assistant has a problem (error ${reply.status}). Please try again later.`;
    if (data?.notes?.length) {
      const notes = el('aside', '');
      notes.append(el('h3', 'Notes it was given'));
      data.notes.forEach((n, i) => {
        const note = el('details', '');
        note.open = i === 0;
        note.append(el('summary', n.title), el('p', n.text));
        notes.append(note);
      });
      card.append(notes);
    }
  } catch {
    text.textContent = 'Could not reach the assistant. Check your connection and try again.';
  }
  form.querySelector('button').disabled = false;
}

form.onsubmit = e => { e.preventDefault(); ask(input.value.trim()); input.value = ''; };
document.querySelectorAll('.try button').forEach(b => { b.onclick = () => ask(b.textContent); });

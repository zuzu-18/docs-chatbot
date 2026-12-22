const form = document.querySelector('form'), input = document.getElementById('q'), log = document.getElementById('log');
const el = (tag, text, cls = '') => Object.assign(document.createElement(tag), { textContent: text, className: cls });

async function ask(question) {
  const card = el('div', '', 'a'), text = el('span', 'Looking through the notes…');
  card.append(el('b', question), text);
  log.prepend(card);
  form.querySelector('button').disabled = true;
  try {
    const reply = await fetch('/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question }) });
    const data = await reply.json();
    text.textContent = reply.ok ? data.answer : typeof data.detail === 'string' ? data.detail : 'Please ask a question of 3 to 300 characters.';
    if (data.sources?.length) card.append(el('small', 'Found in: ' + data.sources.join('; ')));
  } catch {
    text.textContent = 'Could not reach the assistant. Check your connection and try again.';
  }
  form.querySelector('button').disabled = false;
}

form.onsubmit = e => { e.preventDefault(); ask(input.value.trim()); input.value = ''; };
document.querySelectorAll('.try button').forEach(b => { b.onclick = () => ask(b.textContent); });

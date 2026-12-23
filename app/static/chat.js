const $ = s => document.querySelector(s);
const form = $('form'), input = $('#q'), send = $('form button'), log = $('#log'), view = $('main'), start = $('#start'), fresh = $('#new');
const el = (tag, text = '', cls = '') => Object.assign(document.createElement(tag), { textContent: text, className: cls });
const clock = () => new Date().toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
const MARK = '<svg class="mark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="M12 3v18"/><path d="M3 12h18"/><path d="M5.6 5.6l12.8 12.8"/><path d="M18.4 5.6L5.6 18.4"/></svg>';
let busy = false, chat = 0;

const refresh = () => { send.disabled = busy || input.value.trim().length < 3; };
const grow = () => { input.style.height = 'auto'; input.style.height = `${input.scrollHeight}px`; refresh(); };
const down = () => { view.scrollTop = view.scrollHeight; };

async function fetchAnswer(question) {
  try {
    const reply = await fetch('/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question }) });
    // A server error may come back as an HTML page instead of JSON.
    const data = await reply.json().catch(() => null);
    if (data?.answer) return data;
    if (typeof data?.detail === 'string') return { answer: data.detail };
    if (reply.status === 422) return { answer: 'Please ask a question of 3 to 300 characters.' };
    return { answer: `The assistant has a problem (error ${reply.status}). Please try again later.` };
  } catch {
    return { answer: 'Could not reach the assistant. Check your connection and try again.' };
  }
}

function notesUnder(notes) {
  const box = el('details', '', 'notes');
  box.append(el('summary', `Notes it was given (${notes.length})`));
  for (const n of notes) {
    const note = el('div');
    note.append(el('h3', n.title), el('p', n.text));
    box.append(note);
  }
  return box;
}

async function ask(question) {
  if (busy || question.length < 3) return;
  busy = true;
  const mine = chat, began = performance.now();
  start.hidden = true; fresh.hidden = false;

  const me = el('div', '', 'me');
  me.append(el('p', question), el('time', clock()));
  const bot = el('div', '', 'bot busy'), body = el('div'), text = el('div', '', 'text'), timer = el('span');
  bot.innerHTML = MARK;
  text.append(el('b', 'Looking through the notes'), ' ', timer);
  body.append(text);
  bot.append(body);
  log.append(me, bot);
  $('#say').textContent = 'Looking through the notes';
  refresh(); down();
  const seconds = () => (performance.now() - began) / 1000;
  const tick = setInterval(() => { timer.textContent = `${Math.floor(seconds())}s`; }, 200);

  const data = await fetchAnswer(question);
  clearInterval(tick);
  busy = false; refresh();
  if (mine !== chat) return; // the visitor started a new chat meanwhile
  bot.classList.remove('busy');
  text.textContent = '';
  // Words fade in one after another. The full text is in the page at once.
  data.answer.split(/(?<=\s)/).forEach((word, i) => {
    const span = el('span', word);
    span.style.animationDelay = `${Math.min(i * 28, 2200)}ms`;
    text.append(span);
  });
  body.append(el('time', `${clock()}, answered in ${seconds().toFixed(1)} seconds`));
  if (data.notes?.length) body.append(notesUnder(data.notes));
  $('#say').textContent = data.answer;
  down();
}

form.onsubmit = e => {
  e.preventDefault();
  if (send.disabled) return;
  const question = input.value.trim();
  input.value = ''; grow(); ask(question);
};
input.oninput = grow;
input.onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); } };
fresh.onclick = () => { chat++; log.replaceChildren(); start.hidden = false; fresh.hidden = true; input.focus(); };
document.querySelectorAll('.try button').forEach(b => { b.onclick = () => ask(b.textContent); });
if (matchMedia('(hover: hover)').matches) input.focus();

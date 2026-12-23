const $ = s => document.querySelector(s);
const form = $('form'), input = $('#q'), send = $('form button'), log = $('#log'), view = $('main'), root = document.documentElement;
const el = (tag, text = '', cls = '') => Object.assign(document.createElement(tag), { textContent: text, className: cls });
const button = (text, run, cls = '') => Object.assign(el('button', text, cls), { type: 'button', onclick: run });
const clock = at => new Date(at).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
const MARK = '<svg class="mark" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="M12 3v18"/><path d="M3 12h18"/><path d="M5.6 5.6l12.8 12.8"/><path d="M18.4 5.6L5.6 18.4"/></svg>';
const BIN = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13"/></svg>';
const IDEAS = ['What is his current role?', 'How did he cut cloud costs?', 'Which AI tools does he use?', 'How can I contact him?'];

// Chats are kept only in this browser. A chat is { id, at, items: [{ question, at, answer, seconds, notes, next, failed }] }.
const load = () => {
  try {
    const saved = JSON.parse(localStorage.getItem('chats'));
    return Array.isArray(saved) ? saved.filter(c => Array.isArray(c?.items) && c.items.length) : [];
  } catch { return []; }
};
const save = () => { try { localStorage.setItem('chats', JSON.stringify(chats.slice(0, 30))); } catch { /* storage is full or blocked */ } };
// Named after the first real question, so a chat that starts with "hi" is still easy to find.
const nameOf = chat => (chat.items.find(i => i.notes?.length) ?? chat.items[0]).question;
let chats = load(), current = null, busy = null;

const refresh = () => { send.disabled = !!busy || !input.value.trim(); };
const grow = () => { input.style.height = 'auto'; input.style.height = `${input.scrollHeight}px`; refresh(); };
const down = () => { view.scrollTop = view.scrollHeight; };
const menu = open => { document.body.classList.toggle('open', open); $('#menu').setAttribute('aria-expanded', open); };

async function fetchAnswer(question, history) {
  try {
    const reply = await fetch('/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question, history }) });
    // A server error may come back as an HTML page instead of JSON.
    const data = await reply.json().catch(() => null);
    if (reply.ok && data?.answer) return data;
    if (typeof data?.detail === 'string') return { answer: data.detail, failed: true };
    return { answer: `Something went wrong (error ${reply.status}). Please try again later.`, failed: true };
  } catch {
    return { answer: "I couldn't connect. Check your internet and try again.", failed: true };
  }
}

function drawAnswer(item, last, animate) {
  const bot = el('div', '', 'bot'), body = el('div'), text = el('div', '', 'text');
  bot.innerHTML = MARK;
  bot.append(body);
  body.append(text);
  if (animate) {
    // Words fade in one after another. The full text is in the page at once.
    item.answer.split(/(?<=\s)/).forEach((word, i) => {
      const span = el('span', word);
      span.style.animationDelay = `${Math.min(i * 22, 1500)}ms`;
      text.append(span);
    });
  } else text.textContent = item.answer;

  const meta = el('div', '', 'meta');
  meta.append(el('span', `${clock(item.at + item.seconds * 1000)}, took ${item.seconds.toFixed(1)}s`));
  if (!item.failed) {
    const copy = button('Copy', async () => {
      try { await navigator.clipboard.writeText(item.answer); copy.textContent = 'Copied'; } catch { copy.textContent = "Couldn't copy"; }
      setTimeout(() => { copy.textContent = 'Copy'; }, 1500);
    });
    meta.append(copy);
  }
  body.append(meta);
  if (item.notes?.length) {
    const box = el('div', '', 'notes');
    box.hidden = true;
    for (const n of item.notes) {
      const note = el('div');
      note.append(el('h3', n.title), el('p', n.text));
      box.append(note);
    }
    const label = open => `${open ? 'Hide' : 'Show'} the ${item.notes.length} notes used`;
    const toggle = button(label(false), () => {
      box.hidden = !box.hidden;
      toggle.textContent = label(!box.hidden);
      toggle.setAttribute('aria-expanded', !box.hidden);
    });
    toggle.setAttribute('aria-expanded', false);
    meta.append(toggle);
    body.append(box);
  }
  if (last && item.next?.length) {
    const next = el('div', '', animate ? 'next late' : 'next');
    item.next.forEach(q => next.append(button(q, () => ask(q))));
    body.append(next);
  }
  return bot;
}

function drawQuestion(item, animate) {
  const me = el('div', '', animate ? 'me new' : 'me');
  me.append(el('p', item.question), el('time', clock(item.at)));
  return me;
}

function drawBusy(item) {
  const bot = el('div', '', 'bot busy new'), text = el('div', '', 'text'), timer = el('span');
  bot.innerHTML = MARK;
  text.append(el('b', 'Looking through the notes'), ' ', timer);
  bot.append(text);
  const tick = () => {
    timer.textContent = `${Math.floor((Date.now() - item.at) / 1000)}s`;
    if (busy === item) setTimeout(tick, 250);
  };
  tick();
  return bot;
}

function draw(fresh = null) {
  document.body.classList.toggle('empty', !current);
  log.replaceChildren();
  current?.items.forEach((item, i) => {
    log.append(drawQuestion(item, item === fresh && !item.answer));
    log.append(item.answer ? drawAnswer(item, i === current.items.length - 1, item === fresh) : drawBusy(item));
  });
  down();
}

function drawChats() {
  const list = $('#chats'), today = new Date().toDateString();
  list.replaceChildren();
  if (!chats.length) list.append(el('p', 'Your chats will show here. They are saved only in this browser.'));
  let group = '';
  for (const chat of chats) {
    const name = new Date(chat.at).toDateString() === today ? 'Today' : 'Earlier';
    if (name !== group) list.append(el('h2', group = name));
    const row = el('div', '', chat === current ? 'chat on' : 'chat'), title = nameOf(chat);
    const open = button(title, () => { current = chat; menu(false); draw(); drawChats(); });
    if (chat === current) open.setAttribute('aria-current', 'true');
    const remove = button('', () => {
      chats = chats.filter(c => c !== chat);
      if (current === chat) { current = null; draw(); }
      save(); drawChats();
    }, 'icon');
    remove.innerHTML = BIN;
    remove.setAttribute('aria-label', `Delete chat: ${title}`);
    row.append(open, remove);
    list.append(row);
  }
}

async function ask(question) {
  if (busy || !question) return;
  if (!current) { current = { id: Date.now(), at: Date.now(), items: [] }; }
  const chat = current, item = { question, at: Date.now() };
  const history = chat.items.filter(i => i.answer && !i.failed).slice(-3)
    .map(i => ({ question: i.question, answer: i.answer.slice(0, 2000) }));
  chat.items.push(item);
  chat.at = item.at;
  chats = [chat, ...chats.filter(c => c !== chat)];
  busy = item;
  refresh(); draw(item); drawChats();
  $('#say').textContent = 'Looking through the notes';

  const { answer, notes, next, failed } = await fetchAnswer(question, history);
  Object.assign(item, { answer, notes, next, failed, seconds: (Date.now() - item.at) / 1000 });
  busy = null;
  refresh();
  if (chats.includes(chat)) save(); // it may have been deleted meanwhile
  drawChats();
  if (current === chat) { draw(item); $('#say').textContent = answer; }
}

const startNew = () => { current = null; menu(false); draw(); drawChats(); input.focus(); };
const paint = theme => { root.dataset.theme = theme; $('#theme').textContent = theme === 'dark' ? 'Light mode' : 'Dark mode'; $('meta[name=theme-color]').content = theme === 'dark' ? '#1b1c1f' : '#ffffff'; };

form.onsubmit = e => {
  e.preventDefault();
  if (send.disabled) return;
  const question = input.value.trim();
  input.value = ''; grow(); ask(question);
};
input.oninput = grow;
input.onkeydown = e => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); form.requestSubmit(); } };
$('#new').onclick = $('#new2').onclick = startNew;
$('#menu').onclick = () => menu(!document.body.classList.contains('open'));
$('#shade').onclick = () => menu(false);
addEventListener('keydown', e => { if (e.key === 'Escape') menu(false); });
$('#theme').onclick = () => { const t = root.dataset.theme === 'light' ? 'dark' : 'light'; paint(t); try { localStorage.setItem('theme', t); } catch { /* storage is blocked */ } };
IDEAS.forEach(q => $('#ideas').append(button(q, () => ask(q))));
// A reload in the middle of an answer leaves a question without one.
chats.forEach(c => { c.items = c.items.filter(i => i.answer); });
chats = chats.filter(c => c.items.length);
paint(root.dataset.theme || 'dark'); draw(); drawChats();
if (matchMedia('(hover: hover)').matches) input.focus();

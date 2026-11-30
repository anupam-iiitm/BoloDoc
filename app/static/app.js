// Bol-Doctor worker app. Voice in (Web Speech API), voice out (speechSynthesis).
// If the browser has no speech recognition, the typed box works the same way.
const $ = id => document.getElementById(id);
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
let session = null, listening = false, rec = null, busy = false;

const DEMOS = {
  amber: { lang: 'hi', lines: ['Savitri Devi 45', 'haan', 'do din se bukhar hai, sar me dard hai, chakkar jaisa lagta hai', 'nahi', 'nahi', 'nahi', 'nahi'] },
  red:   { lang: 'hi', lines: ['Ramesh Kumar 58', 'haan', 'seene me dard hai aur saans phool rahi hai'] },
  preg:  { lang: 'hi', lines: ['Sunita Devi 24', 'haan', 'pet me dard hai aur pair me sujan hai, sar dard bhi', 'do din se', 'nahi', 'nahi', 'haan', 'nahi'] },
  baby:  { lang: 'hi', lines: ['Baby of Rekha 0', 'haan', 'bachcha doodh nahi pi raha aur bukhar hai'] },
  snake: { lang: 'hi', lines: ['Raju 30', 'haan', 'saanp ne kaata hai pair me'] },
  green: { lang: 'hi', lines: ['Meena 7', 'haan', 'ek din se halki khansi hai', 'nahi', 'nahi'] },
  ta:    { lang: 'ta', lines: ['லட்சுமி 38', 'ஆம்', 'மூன்று நாளாக காய்ச்சல் மற்றும் தலைவலி', 'இல்லை', 'இல்லை', 'இல்லை', 'இல்லை'] },
  bn:    { lang: 'bn', lines: ['রহিম 52', 'হ্যাঁ', 'দুই দিন ধরে জ্বর আর বমি', 'না', 'না', 'না', 'না'] },
};

function speak(text, lang) {
  if (!('speechSynthesis' in window)) return;
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.lang = lang || 'hi-IN';
  u.onstart = () => $('wave').classList.add('on');
  u.onend = u.onerror = () => $('wave').classList.remove('on');
  speechSynthesis.speak(u);
}

const STEPMAP = { name: 0, ask_age: 0, confirm: 0, complaint: 1, duration: 2, breath: 3, chest: 3, pregnant: 3, chronic: 3, done: 4 };
function setStep(st) {
  const i = STEPMAP[st] ?? 0;
  document.querySelectorAll('#steps li').forEach((li, k) => { li.className = k < i ? 'done' : k === i ? 'now' : ''; });
}
function render(r) {
  setStep(r.step);
  $('bot').textContent = r.say;
  $('options').innerHTML = '';
  (r.options || []).forEach(o => {
    const b = document.createElement('button');
    b.textContent = o.replace('_', ' ');
    b.onclick = () => send(o, 1.0, true);
    $('options').appendChild(b);
  });
  const rc = r.record || {};
  const pills = a => (a || []).map(x => '<span class="pill">' + x.replace('_', ' ') + '</span>').join('') || '-';
  $('record').innerHTML =
    '<dt>Name</dt><dd>' + (rc.name || '-') + '</dd><dt>Age</dt><dd>' + (rc.age ?? '-') + '</dd>' +
    '<dt>Symptoms</dt><dd>' + pills(rc.symptoms) + '</dd>' +
    '<dt>Days</dt><dd>' + (rc.duration_days ?? '-') + '</dd>' +
    '<dt>Danger signs</dt><dd>' + ((rc.danger || []).map(x => '<span class="pill danger">' + x.replace('_', ' ') + '</span>').join('') || '-') + '</dd>';
  if (r.done && r.result) {
    const x = r.result, el = $('result');
    const title = { red: 'See a doctor TODAY', amber: 'Visit the health centre this week', green: 'Rest at home' }[x.level];
    const icon = { red: '!', amber: '&#9888;', green: '&#10003;' }[x.level];
    el.className = 'result ' + x.level; el.hidden = false;
    el.innerHTML = '<div class="ring">' + icon + '</div><div><h2>' + title + '</h2><p>' + x.advice + '</p><small>Why: ' + x.reasons.join('; ') +
      '. Sent to the doctor. Not a diagnosis.</small></div>';
    document.body.classList.toggle('redalert', x.level === 'red');
    if (x.level === 'red') el.insertAdjacentHTML('beforeend', '<div class="callrow"><a class="call" href="tel:108">Call 108 (ambulance)</a><a class="call alt" href="tel:102">Call 102 (mother and child transport)</a></div>');
    else el.insertAdjacentHTML('beforeend', '<div class="callrow"><label>Follow-up date <input type="date" id="fu"></label><span id="fumsg"></span></div>');
    if ($('fu')) $('fu').onchange = () => { localStorage.setItem('bd_fu_' + x.case_id, $('fu').value);  $('fumsg').textContent = 'Saved on this phone'; };
    $('mic').disabled = true;
    if (x.case_id) pollStatus(x.case_id);
    el.scrollIntoView({ block: 'end', behavior: 'smooth' });
  }
  speak(r.say, r.lang);
}

async function post(url, body) {
  const res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  return res.json();
}

async function start(lang, training) {
  document.body.classList.remove('redalert'); $('training').hidden = !training;
  $('result').hidden = true; $('you').hidden = true;
  const r = await post('/api/start', { lang: lang || $('lang').value, training: !!training });
  session = r.session;
  $('mic').disabled = !SR;
  $('status').textContent = SR ? 'Tap the mic and speak' : 'This browser has no speech recognition, type below';
  render(r);
  return r;
}

async function send(text, confidence, fromButton) {
  if (!session || busy) return;
  busy = true;
  $('you').hidden = false; $('you').textContent = text;
  const lang = $('lang').value;
  const WORDS = {
    yes: { hi: 'haan', hi_dev: 'हाँ', ta: 'ஆம்', bn: 'হ্যাঁ', en: 'yes' },
    no:  { hi: 'nahi', hi_dev: 'नहीं', ta: 'இல்லை', bn: 'না', en: 'no' },
  };
  // answer buttons send the spoken word for the chosen language
  const t = (fromButton && WORDS[text]) ? WORDS[text][lang] : text;
  const r = await post('/api/turn', { session, text: t, confidence, lang });
  busy = false;
  render(r);
}

function listen() {
  if (!SR || !session) return;
  if (listening) { rec && rec.stop(); return; }
  rec = new SR();
  const langs = { hi: 'hi-IN', hi_dev: 'hi-IN', ta: 'ta-IN', bn: 'bn-IN', en: 'en-IN' };
  rec.lang = langs[$('lang').value] || 'hi-IN';
  rec.interimResults = true; rec.maxAlternatives = 1;
  rec.onstart = () => { listening = true; $('wave').classList.add('on'); $('mic').classList.add('listening'); $('status').textContent = 'Listening...'; };
  rec.onresult = e => {
    const res = e.results[e.results.length - 1];
    $('you').hidden = false; $('you').textContent = res[0].transcript;
    if (res.isFinal) send(res[0].transcript, res[0].confidence);
  };
  rec.onerror = e => { $('status').textContent = 'Mic problem (' + e.error + '). You can type instead.'; };
  rec.onend = () => { listening = false; $('wave').classList.remove('on'); $('mic').classList.remove('listening'); if (!busy) $('status').textContent = 'Tap the mic and speak'; };
  rec.start();
}

async function playDemo(name) {
  const d = DEMOS[name];
  $('lang').value = d.lang;
  speechSynthesis && speechSynthesis.cancel();
  await start(d.lang, true);
  for (const line of d.lines) {
    await new Promise(r => setTimeout(r, 1500));
    if ($('result').hidden === false) break;
    // show the "speech" arriving word by word, like live recognition
    const words = line.split(' '); $('you').hidden = false; $('you').textContent = '';
    for (const w of words) { $('you').textContent += (w + ' '); await new Promise(r => setTimeout(r, 110)); }
    await send(line, 0.9);
  }
}

$('newBtn').onclick = () => {
  if (!$('consent').checked) { $('status').textContent = 'Please ask the patient for consent first (tick the box above).'; $('consent').focus(); return; }
  start();
};
$('wipe').onclick = async () => {
  if (!confirm('Delete all cases stored by this app?')) return;
  await post('/api/reset', {}); $('result').hidden = true; $('bot').textContent = 'All case data deleted.';
};
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
$('mic').onclick = listen;
$('typeForm').onsubmit = e => { e.preventDefault(); const v = $('typed').value.trim(); $('typed').value = ''; if (v) send(v, 1.0); };
document.querySelectorAll('[data-demo]').forEach(b => b.onclick = () => playDemo(b.dataset.demo));

let pollT = null;
function pollStatus(id) {
  clearInterval(pollT);
  const el = document.createElement('div'); el.className = 'loop'; el.id = 'loop'; el.textContent = 'Doctor response: waiting...';
  const old = $('loop'); if (old) old.remove(); $('result').appendChild(el);
  pollT = setInterval(async () => {
    try {
      const r = await post('/api/status', { id });
      if (r.status && r.status !== 'new') { el.textContent = 'Doctor response: ' + r.response; el.classList.add('got'); clearInterval(pollT); }
    } catch (e) {}
  }, 2500);
}

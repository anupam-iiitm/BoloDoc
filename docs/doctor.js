const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
async function load() {
  const cases = await (await fetch('/api/cases')).json();
  document.getElementById('count').textContent = '(' + cases.length + ')';
  const n = l => cases.filter(c => c.level === l).length;
  document.getElementById('stats').innerHTML =
    '<div class="stat"><b>' + cases.length + '</b><span>Total cases</span></div>' +
    '<div class="stat red"><b>' + n('red') + '</b><span>See today</span></div>' +
    '<div class="stat amber"><b>' + n('amber') + '</b><span>This week</span></div>' +
    '<div class="stat green"><b>' + n('green') + '</b><span>Rest at home</span></div>';
  document.getElementById('empty').hidden = cases.length > 0;
  document.getElementById('rows').innerHTML = cases.map(c => {
    const syms = c.symptoms.map(s => '<span class="pill">' + esc(s.replace('_', ' ')) + '</span>').join('') +
      c.danger.map(s => '<span class="pill danger">' + esc(s.replace('_', ' ')) + '</span>').join('');
    return '<tr class="' + c.level + '"><td><span class="badge ' + c.level + '">' + c.level + '</span></td>' +
      '<td>' + esc(c.time) + '</td><td>' + esc(c.name) + (c.age != null ? ', ' + c.age : '') + '</td><td>' + syms + '</td>' +
      '<td>' + esc((c.reasons || []).join('; ')) + '</td><td>' + esc((c.said || []).slice(-2).join(' / ')) + '</td></tr>';
  }).join('');
}
load(); setInterval(load, 2000);

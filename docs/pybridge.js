// Runs the real Python backend (py/agents.py + py/server.py) in the browser with Pyodide and routes /api/* fetches to it.
// Used only by the GitHub Pages build. The local/Docker build uses server.py over HTTP instead.
(() => {
  const PY = 'https://cdn.jsdelivr.net/pyodide/v0.26.4/full/';
  const realFetch = window.fetch.bind(window);
  let booting = null;
  const load = src => new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.appendChild(s); });
  function boot() {
    if (booting) return booting;
    booting = (async () => {
      await load(PY + 'pyodide.js');
      const py = await loadPyodide({ indexURL: PY });
      for (const f of ['agents.py', 'server.py']) py.FS.writeFile(f, await (await realFetch('py/' + f)).text());
      py.runPython('import json, server');
      return py;
    })();
    return booting;
  }
  const resp = (code, text) => new Response(text, { status: code, headers: { 'Content-Type': 'application/json' } });
  window.fetch = async (url, opts = {}) => {
    const m = String(url).match(/(?:^|\/)(api\/[a-z]+)/);
    if (!m) return realFetch(url, opts);
    const path = '/' + m[1], method = (opts.method || 'GET').toUpperCase();
    if (method === 'GET' && path === '/api/cases') {   // doctor page: cases are shared through localStorage
      return resp(200, localStorage.getItem('bd_cases') || '[]');
    }
    const store = () => JSON.parse(localStorage.getItem('bd_cases') || '[]');
    if (path === '/api/action' || path === '/api/status') {   // doctor <-> ASHA closed loop, shared through localStorage
      const body = JSON.parse(opts.body || '{}'), cs = store(), c = cs.find(x => x.id === body.id);
      const LBL = { ack: 'Doctor acknowledged', call: 'Doctor will call the ASHA worker', refer: 'Refer now: call 108 for transport', clinic: 'Come to the health centre today', ok: 'Doctor agrees with the level', raise: 'Doctor raised the level to RED' };
      if (!c) return resp(404, '{"error":"no such case"}');
      if (path === '/api/action' && LBL[body.action]) {
        c.status = body.action === 'raise' ? 'escalated' : 'acknowledged';
        c.response = LBL[body.action] + (body.note ? ': ' + String(body.note).slice(0, 200) : '');
        if (body.action === 'raise') c.level = 'red';
        localStorage.setItem('bd_cases', JSON.stringify(cs));
      }
      return resp(200, JSON.stringify(path === '/api/status' ? { status: c.status, response: c.response, level: c.level } : c));
    }
    if (path === '/api/audit') return resp(200, '[]');
    const py = await boot();
    py.globals.set('_m', method); py.globals.set('_p', path); py.globals.set('_b', opts.body || '{}');
    const out = py.runPython('_c, _o = server.handle(_m, _p, json.loads(_b)); json.dumps([_c, _o])');
    const [code, text] = JSON.parse(out);
    if (path === '/api/turn' || path === '/api/reset') {
      py.globals.set('_m', 'GET'); py.globals.set('_p', '/api/cases');
      const fresh = JSON.parse(JSON.parse(py.runPython('json.dumps(server.handle(_m, _p, {})[1])'))), old = store();
      fresh.forEach(c => { const o = old.find(x => x.id === c.id); if (o) { c.status = o.status; c.response = o.response; if (o.level === 'red') c.level = 'red'; } });
      localStorage.setItem('bd_cases', JSON.stringify(fresh));
    }
    return resp(code, text);
  };
  if (document.getElementById('newBtn')) boot();   // warm up on the worker page
})();

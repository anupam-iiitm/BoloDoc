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
    const py = await boot();
    py.globals.set('_m', method); py.globals.set('_p', path); py.globals.set('_b', opts.body || '{}');
    const out = py.runPython('_c, _o = server.handle(_m, _p, json.loads(_b)); json.dumps([_c, _o])');
    const [code, text] = JSON.parse(out);
    if (path === '/api/turn' || path === '/api/reset') {
      py.globals.set('_m', 'GET'); py.globals.set('_p', '/api/cases');
      localStorage.setItem('bd_cases', JSON.parse(py.runPython('json.dumps(server.handle(_m, _p, {})[1])')));
    }
    return resp(code, text);
  };
  if (document.getElementById('newBtn')) boot();   // warm up on the worker page
})();

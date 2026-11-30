#!/bin/sh
# Builds docs/ : a static copy of the app that runs the SAME Python (agents.py + server.py) in the browser via Pyodide,
# so GitHub Pages can host a live demo with no server. Run from repo root: sh build_pages.sh
set -e
rm -rf docs && mkdir -p docs/py
cp app/agents.py app/server.py docs/py/
cp app/static/style.css app/static/app.js app/static/doctor.js docs/
sed -e 's#href="/style.css"#href="style.css"#' -e 's#href="/doctor"#href="doctor.html"#' -e 's#"/manifest.webmanifest"#"manifest.webmanifest"#' -e 's#"/icon.svg"#"icon.svg"#' -e 's#<script src="/app.js">#<script src="pybridge.js"></script><script src="app.js">#' app/static/index.html > docs/index.html
sed -e 's#"/manifest.webmanifest"#"manifest.webmanifest"#' -e 's#"/icon.svg"#"icon.svg"#' -e 's#href="/"#href="index.html"#' -e 's#href="/style.css"#href="style.css"#' -e 's#src="/doctor.js"#src="pybridge.js"></script><script src="doctor.js"#' app/static/doctor.html > docs/doctor.html
cp pybridge.js docs/pybridge.js
cp app/static/sw.js app/static/manifest.webmanifest app/static/icon.svg docs/
touch docs/.nojekyll

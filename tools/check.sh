#!/bin/sh
# Vérifie la syntaxe du script de index.html (aucune dépendance hors python3 et node).
set -e
cd "$(dirname "$0")/.."
python3 - <<'PY'
import re
h = open('index.html', encoding='utf-8').read()
s = re.findall(r'<script>(.*?)</script>', h, re.S)[-1]
open('/tmp/app.js', 'w', encoding='utf-8').write(s)
PY
node --check /tmp/app.js
echo "Syntaxe OK"

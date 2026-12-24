#!/bin/bash
# check.sh: a quick check of the program, without a graphics card, downloads or windows. One test per core. Windows (Git Bash) and Linux: bash tools/check.sh
source "$(dirname "${BASH_SOURCE[0]}")/../rutas.sh"; cd "$FORJA" || exit 1
export T=$(cygpath -m "$(mktemp -d)"); trap 'rm -rf "$T"' EXIT
export PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf-8 PYTHONPATH=$FORJA/app FORJA_NO_BROWSER=1 FORJA_CHAT=$T/chat.jsonl FORJA_NOW=$T/now.json
export LIST='{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
files() { find . \( -name .git -o -name .venv -o -name programs -o -name modelos -o -name comfy -o -name python -o -name skintokens -o -name salida \) -prune -o -type f \( "$@" \) -print; }
one() {   # says nothing if it goes well
  local o; o=$(bash -c "$1" 2>&1) && return
  case $o in *"No module named 'tkinter'"*|*"No module named 'xatlas'"*) echo "skipped, $(grep -oE "'(tkinter|xatlas)'" <<< "$o" | tail -n 1) is missing: $1" >> "$T/skipped";; *) printf 'FAIL: %s\n%s\n' "$1" "$(tail -n 3 <<< "$o")" | tee -a "$T/failed";; esac
}
export -f files one
{
  files -name '*.sh' -o -path './linux/bin/*' | sed 's/^/bash -n /'
  cat <<'END'
files -name '*.py' | py -X utf8 -W ignore -c "import sys; [compile(open(f, encoding='utf-8').read(), f, 'exec') for f in sys.stdin.read().split('\n') if f]"
source prueba1/comun.sh; [ $(libre) -gt 0 ] && [ $(fisica) -gt 0 ]
py -X utf8 instala.py
py -X utf8 instala.py test
py -X utf8 bob-local/bob_local/equipo.py | py -c "import json, sys; c = json.load(sys.stdin); assert c['ram'] >= c['free'] > 0 and c['spare'] > 0 and c['disks'], c"
py -X utf8 -c "from forja3d import engine; assert engine.command()"
py -X utf8 app/forja3d/blender_ai.py test
py -X utf8 -m forja3d.live test
mkdir "$T/p"; py -X utf8 bob-local/pinta.py prueba "$T/p"
END
  B=bob-local/bob_local   # the tests of each file; Paintlore does not have all of them
  for t in 'paintlore.py test' "$B/conecta.py test" "$B/ahora.py" "$B/charla.py" "$B/busca.py --test" "$B/idiomas.py" "$B/elige.py test" "$B/encargo.py test" "$B/persona.py prueba" "$B/escena.py prueba" "$B/historia.py prueba" 'video/libre.py prueba' 'video/fidelidad.py prueba'; do [ -f "${t%% *}" ] && echo "py -X utf8 $t"; done
  for s in paintlore.py $B/conecta.py; do [ -f $s ] && echo "echo \"\$LIST\" | FORJA_ROOT=\$T py -X utf8 $s > \$T/tools.json && grep -q '\"name\": \"build\"' \$T/tools.json"; done   # the MCP server starts and answers
} > "$T/list"
xargs -d '\n' -n 1 -P "$(nproc)" bash -c 'one "$1"' _ < "$T/list"
touch "$T/skipped"; cat "$T/skipped"; [ -s "$T/failed" ] && exit 1
echo "all ok, $(($(wc -l < "$T/list") - $(wc -l < "$T/skipped"))) checks in $SECONDS s"

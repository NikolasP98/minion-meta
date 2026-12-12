#!/bin/sh
# Execute the pinned Hub inside a namespace with only the fixture's socket relays.
set -eu

if [ "$#" -ne 4 ]; then
  echo "usage: $0 bootstrap|migrate|build|serve|serve-built|seed-pair HUB_TREE BRIDGE_DIR NODE_ROOT" >&2
  exit 2
fi
mode=$1
case "$mode" in bootstrap|migrate|build|serve|serve-built|seed-pair) ;; *) exit 2 ;; esac
tree=$(realpath "$2")
bridge=$(realpath "$3")
node=$(realpath "$4")
here=$(dirname "$(realpath "$0")")
bun=$(realpath "$(command -v bun)")
test -f "$tree/.env.s1"
test "$(stat -c '%u:%a' "$bridge")" = "$(id -u):700"
test "$(stat -c '%u:%a' "$tree/.env.s1")" = "$(id -u):600"

exec bwrap --unshare-all --die-with-parent --new-session --clearenv \
  --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib /lib64 \
  --symlink usr/bin /bin --proc /proc --dev /dev --tmpfs /tmp \
  --dir /tools --ro-bind "$node" /tools/node --ro-bind "$bun" /tools/bun \
  --ro-bind "$here/relay.mjs" /tools/relay.mjs --bind "$bridge" /bridge \
  --ro-bind "$here/seed-pair.mjs" /tools/seed-pair.mjs --bind "$tree" /app \
  --chdir /app --setenv HOME /tmp --setenv PATH /tools/node/bin:/tools:/usr/bin \
  -- /usr/bin/bash -eu -c '
    if [ "$1" = build ]; then
      exec env DESKTOP=1 bun --env-file=.env.s1 run build
    fi
    endpoints=(tcp:54421 unix:/bridge/api.sock tcp:54422 unix:/bridge/sql.sock
      tcp:18891 unix:/bridge/gateway-a.sock tcp:18892 unix:/bridge/gateway-b.sock)
    case "$1" in serve|serve-built) endpoints+=(unix:/bridge/hub.sock tcp:5199) ;; esac
    node /tools/relay.mjs "${endpoints[@]}" &
    transport=$!
    trap "kill $transport 2>/dev/null || true" EXIT
    for attempt in {1..30}; do
      if (true >/dev/tcp/127.0.0.1/54422) 2>/dev/null; then break; fi
      kill -0 "$transport"
      sleep .1
    done
    case "$1" in
      bootstrap)
        mkdir -p data/qa
        bun --env-file=.env.s1 scripts/qa/db-bootstrap.ts
        bun --env-file=.env.s1 src/server/run-migrations.ts
        bun --env-file=.env.s1 scripts/qa/seed/index.ts
        ;;
      migrate)
        bun --env-file=.env.s1 scripts/qa/db-bootstrap.ts
        bun --env-file=.env.s1 src/server/run-migrations.ts
        ;;
      seed-pair)
        bun --env-file=.env.s1 /tools/seed-pair.mjs
        ;;
      serve)
        node --env-file=.env.s1 node_modules/vite/bin/vite.js dev --host 127.0.0.1 --port 5199 --strictPort
        ;;
      serve-built)
        HOST=127.0.0.1 PORT=5199 ORIGIN=http://127.0.0.1:5199 node --env-file=.env.s1 build/index.js
        ;;
    esac
  ' sh "$mode"

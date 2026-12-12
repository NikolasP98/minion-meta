#!/bin/sh
# Run one exact, already present arm64 image as a loopback-only synthetic Gateway.
set -eu

if [ "$#" -ne 3 ]; then
  echo "usage: $0 a|b LOCAL_IMAGE_ID SOURCE_COMMIT" >&2
  exit 2
fi
slot=$1
image=$2
revision=$3
case "$slot" in a|b) ;; *) exit 2 ;; esac
printf '%s\n' "$image" | grep -Eq '^sha256:[a-f0-9]{64}$'
printf '%s\n' "$revision" | grep -Eq '^[a-f0-9]{40}$'

work="$HOME/.local/state/minion-item136-s1"
state="$work/$slot"
test "$(stat -c '%u:%a' "$work")" = "$(id -u):700"
test "$(stat -c '%u:%a' "$state")" = "$(id -u):700"
test "$(stat -c '%u:%a' "$state/token")" = "$(id -u):600"
test ! -L "$state/token"
test "$(docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}} {{index .Config.Labels "org.opencontainers.image.revision"}}' "$image")" = "$image linux/arm64 $revision"

# Only relay sockets and a synthetic token are exposed to the isolated process.
exec timeout --signal=TERM --kill-after=15s 1200 docker run --rm --init --pull=never \
  --name "item136-s1-gateway-$slot" --label minion.item=136-s1 \
  --network=none --no-healthcheck --cap-drop=ALL --security-opt=no-new-privileges \
  --memory=1024m --memory-swap=1024m --cpus=1 --pids-limit=150 --stop-timeout=40 \
  --read-only --tmpfs /tmp:rw,mode=1777,size=256m --user=node \
  --env NODE_OPTIONS=--max-old-space-size=640 --env MINION_SKIP_CHANNELS=1 --env CI=true \
  --mount "type=bind,src=$work/relay.mjs,dst=/fixture-relay.mjs,readonly" \
  --mount "type=bind,src=$state,dst=/bridge" \
  --entrypoint sh "$image" -ec '
    test ! -S /var/run/docker.sock
    test ! -S /var/run/tailscale/tailscaled.sock
    export MINION_STATE_DIR=/tmp/minion-state
    export MINION_CONFIG_PATH=$MINION_STATE_DIR/minion.json
    export MINION_GATEWAY_TOKEN=$(cat /bridge/token)
    export MINION_FIXTURE_ID="item136-s1-$1"
    mkdir -m 700 "$MINION_STATE_DIR"
    node -e '\''
      const fs = require("node:fs");
      const gateway = {
        mode: "local", bind: "loopback",
        controlUi: { enabled: false, allowInsecureAuth: true, dangerouslyDisableDeviceAuth: true },
        auth: { mode: "token" },
        hubMetrics: { enabled: true, hubUrl: "http://127.0.0.1:5199",
          apiKey: process.env.MINION_GATEWAY_TOKEN, serverId: process.env.MINION_FIXTURE_ID },
      };
      fs.writeFileSync(process.env.MINION_CONFIG_PATH,
        JSON.stringify({ plugins: { enabled: false }, gateway }), { mode: 0o600 });
    '\''
    node /fixture-relay.mjs unix:/bridge/gateway.sock tcp:18891 tcp:5199 unix:/bridge/callback.sock &
    exec node /app/minion.mjs gateway run --bind loopback --port 18891
  ' sh "$slot"

#!/bin/sh
# Run one exact, already present arm64 image as a loopback-only synthetic Gateway.
set -eu
umask 077

self=$(realpath "$0")
work="$HOME/.local/state/minion-item136-s1"
remote="$HOME/.local/state/minion-item136-s1-protopi"
protopi=no
slice_option=
fixture_user="$(id -u):$(id -g)"
self_slice=/item136fixture.slice
if [ "$self" = "$remote/gateway-fixture.sh" ]; then
  work=$remote
  protopi=yes
  engine="$work/protopi_engine.py"
  case "${1:-}" in
    engine-preflight|engine-start|engine-scope|engine-stop|engine-recover|engine-quarantine|inventory-v2|register-tunnel)
      exec python3 -B "$engine" "$1"
      ;;
    fast-lease)
      shift
      exec python3 -B "$work/fast_host.py" "$@"
      ;;
    callback-proof)
      exec python3 -B "$work/fixture_routes.py" "$@"
      ;;
  esac
  self_slice=$(python3 -B "$engine" verify)
  slice_option=--slice=item136protopi.slice
  worker_cgroup=$(cat "/proc/$$/cgroup")
  case "$worker_cgroup" in "0::$self_slice/"*) bounded=yes ;; *) bounded=no ;; esac
  case "${1:-}" in
    provision-worker|provision-post)
      test "$bounded" = yes
      ;;
    expire-supabase|stop|expire-slot|fast-import)
      if [ "$bounded" = no ]; then
        exec systemd-run --user --quiet --wait --pipe --collect "$slice_option" \
          --property=RuntimeMaxSec=150s --property=TimeoutStopSec=40s \
          --setenv="MINION_FIXTURE_TRANSITION=${MINION_FIXTURE_TRANSITION:-}" "$self" "$@"
      fi
      ;;
  esac
  unset DOCKER_CONTEXT DOCKER_TLS DOCKER_TLS_VERIFY DOCKER_CERT_PATH
  export DOCKER_HOST="unix://$work/engine.sock" DOCKER_CONFIG="$work/docker-config"
  # Root inside this rootless engine maps to the unprivileged host operator.
  fixture_user=0:0
elif [ "$(hostname -s)" = protopi ]; then
  printf '%s\n' 'Protopi requires the dedicated rootless fixture helper path' >&2
  exit 1
fi
test "$(stat -c '%u:%a' "$work")" = "$(id -u):700"
scoped_gateway() {
  test "$(docker inspect --format '{{index .Config.Labels "minion.item"}}' "$1")" = 136-s1
}

# Serialize the ownership check with a launch or exact stop. The bounded
# engine expiry may fence the fixture independently of candidate admission.
guard_mutation() {
  if [ "$protopi" = yes ]; then
    exec 8>"$work/fast-mutation.lock"
    flock 8
    python3 -B "$work/fast_host.py" check "${MINION_FIXTURE_TRANSITION:-}"
  fi
}

project=minion-hub-item136-s1
project_timer=item136-s1-supabase-expire

require_default_container_limit() {
  # The daemon must already place new containers under this hard parent limit.
  # Do not install daemon configuration or adjust shared host cgroups here.
  root="/sys/fs/cgroup$self_slice"
  test "$(cat "$root/memory.max")" = 1677721600
  test "$(cat "$root/memory.swap.max")" = 0
  test "$(cat "$root/cpu.max")" = "200000 100000"
  image=sha256:10c300461caa86085aa698f7ce5c29639e0def2caf9ccd59a473badf039b8d34
  probe=item136-s1-cgroup-probe
  docker run --detach --rm --pull=never --name "$probe" --label minion.item=136-s1-budget \
    --network=none --memory=48m --memory-swap=48m --cpus=0.1 --pids-limit=12 \
    --entrypoint /bin/sleep "$image" 20 >/dev/null
  pid=$(docker inspect -f '{{.State.Pid}}' "$probe")
  group=$(cat "/proc/$pid/cgroup")
  if [ "$(docker inspect -f '{{index .Config.Labels "minion.item"}}' "$probe")" = 136-s1-budget ]; then
    docker stop --timeout 2 "$probe" >/dev/null
  fi
  case "$group" in "0::$self_slice/"*) ;; *) return 1 ;; esac
  printf 'fixture startup parent: %s with memory.max=1677721600 memory.swap.max=0 cpu.max=200000/100000\n' "$group"
}

verify_project_cgroups() {
  for service in db auth kong rest; do
    pid=$(docker inspect -f '{{.State.Pid}}' "supabase_${service}_$project")
    group=$(cat "/proc/$pid/cgroup")
    case "$group" in "0::$self_slice/"*) ;; *) return 1 ;; esac
    printf 'fixture service %s cgroup %s\n' "$service" "$group"
  done
}
project_cli() {
  cli=$(realpath "$1")
  test -x "$cli"
  test -f "$work/supabase/config.toml"
  grep -Fxq 'project_id = "minion-hub-item136-s1"' "$work/supabase/config.toml"
  test ! -e "$work/supabase/.temp/project-ref"
}

require_provision_capacity() {
  # Budget the whole pair and preserve the reserve before any project service starts.
  available=$(awk '/^MemAvailable:/{print int($2/1024)}' /proc/meminfo)
  printf 'fixture provisioning preflight: available=%s MiB, required=2112 MiB\n' "$available"
  test "$available" -ge 2112
  containers=$(docker ps -a --filter "label=com.supabase.cli.project=$project" --format '{{.Names}}')
  volumes=$(docker volume ls --filter "label=com.supabase.cli.project=$project" --format '{{.Name}}')
  test -z "$containers" && test -z "$volumes" || return 1
  if [ "$protopi" = yes ]; then
    test ! -e "$work/engine-draining.json"
    python3 -B "$engine" ports-free
    volumes=$(docker volume ls --format '{{.Name}}')
    test -z "$volumes"
  fi
}

case "${1:-}" in
  engine-docker)
    test "$protopi" = yes
    test "$#" -eq 10 && test "$2:$3:$5:$6:$7" = 'exec:-i:node:--input-type=module:-'
    case "$4:$8" in item136-s1-gateway-a:a|item136-s1-gateway-b:b) ;; *) exit 2 ;; esac
    printf '%s\n' "$9" | grep -Eq '^[a-f0-9-]{36}$'
    printf '%s\n' "${10}" | grep -Eq '^[a-f0-9]{64}$'
    scoped_gateway "$4"
    shift
    exec docker "$@"
    ;;
  provision-supabase)
    test "$#" -eq 2
    project_cli "$2"
    require_provision_capacity
    case "$self$cli" in *[!a-zA-Z0-9._/-]*) exit 2 ;; esac
    systemd-run --user --quiet ${slice_option:+"$slice_option"} --unit "$project_timer" --on-active=90m \
      --property=RuntimeMaxSec=150s --property=TimeoutStopSec=40s \
      "$self" expire-supabase "$cli"
    systemd-run --user --wait --collect ${slice_option:+"$slice_option"} --unit item136-s1-supabase-provision \
      --property=Type=exec --property=RuntimeMaxSec=150s --property=TimeoutStopSec=40s \
      --property="ExecStopPost=$self provision-post $cli" "$self" provision-worker "$cli"
    exit
    ;;
  provision-worker|provision-post)
    test "$#" -eq 2
    project_cli "$2"
    if [ "$1" = provision-post ]; then
      if [ "${SERVICE_RESULT:-unknown}" != success ]; then "$self" expire-supabase "$cli"; fi
      exit
    fi
    exec 9>"$work/provision.lock"
    flock -n 9
    test -n "${INVOCATION_ID:-}"
    systemctl --user is-active --quiet "$project_timer.timer"
    require_provision_capacity
    cleanup_failed_provision() {
      code=$?
      trap - EXIT
      if [ "$code" -ne 0 ]; then
        "$self" expire-supabase "$cli" || printf '%s\n' 'fixture cleanup will retry via systemd' >&2
      fi
      exit "$code"
    }
    trap cleanup_failed_provision EXIT
    trap 'exit 130' HUP INT TERM
    require_default_container_limit
    if [ "$protopi" = yes ]; then
      docker network create --label minion.item=136-s1-network \
        --opt com.docker.network.bridge.host_binding_ipv4=127.0.0.1 item136-s1-qa >/dev/null
    fi
    "$cli" start --workdir "$work" --network-id item136-s1-qa \
      -x studio,inbucket,storage,imgproxy,meta,realtime,edge-runtime,functions,analytics,vector \
      >"$work/provision.log" 2>&1
    "$self" target-peers >/dev/null
    services=$(docker ps -a --filter "label=com.supabase.cli.project=$project" --format '{{.Names}}')
    test "$(printf '%s\n' "$services" | wc -l)" -eq 4
    verify_project_cgroups
    "$self" budget-supabase
    exit
    ;;
  fast-import)
    test "$protopi:$#:$bounded" = yes:2:yes
    guard_mutation
    test -n "${MINION_FIXTURE_TRANSITION:-}"
    printf '%s\n' "$2" | grep -Eq '^[a-f0-9]{64}$'
    exec python3 -B "$work/fast_host.py" load "$2"
    ;;
  fast-ready)
    test "$protopi:$#" = yes:3
    case "$2" in a|b) ;; *) exit 2 ;; esac
    printf '%s\n' "$3" | grep -Eq '^[a-f0-9]{64}$'
    name="item136-s1-gateway-$2"
    scoped_gateway "$name"
    test "$(docker inspect -f '{{.Id}} {{.State.Running}}' "$name")" = "$3 true"
    exec docker exec -i --workdir /app "$3" node --input-type=module - <"$work/gateway-readiness.mjs"
    ;;
  fast-slot-status)
    test "$protopi:$#" = yes:2
    case "$2" in a|b) ;; *) exit 2 ;; esac
    docker info -f '{{.ServerVersion}}' >/dev/null
    name="item136-s1-gateway-$2"
    state=$(systemctl --user show "item136-fast-slot-$2.service" -p ActiveState --value)
    if docker inspect "$name" >/dev/null 2>&1; then
      scoped_gateway "$name"
      id=$(docker inspect -f '{{.Id}}' "$name")
      printf '{"container":"%s","settled":false}\n' "$id"
    else
      case "$state" in
        inactive|failed) printf '{"container":null,"settled":true}\n' ;;
        *) printf '{"container":null,"settled":false}\n' ;;
      esac
    fi
    exit
    ;;
  target-peers)
    for entry in 'kong 8000 55421' 'db 5432 55422'; do
      set -- $entry
      name="supabase_${1}_$project"
      test "$(docker inspect -f '{{index .Config.Labels "com.supabase.cli.project"}} {{.State.Running}}' "$name")" = "$project true"
      format="{{range index .NetworkSettings.Ports \"$2/tcp\"}}{{.HostIp}}:{{.HostPort}}{{end}}"
      test "$(docker inspect -f "$format" "$name")" = "127.0.0.1:$3"
    done
    if [ "$protopi" = yes ]; then python3 -B "$engine" project-ports >/dev/null; fi
    printf '%s\n' "$project"
    exit
    ;;
  inventory)
    docker ps -a --filter label=minion.item=136-s1 --format '{{.Names}}'
    docker ps -a --filter label=minion.item=136-s1-budget --format '{{.Names}}'
    docker ps -a --filter "label=com.supabase.cli.project=$project" --format '{{.Names}}'
    for slot in a b; do
      for endpoint in gateway callback; do
        path="$work/$slot/$endpoint.sock"
        if [ -e "$path" ] || [ -L "$path" ]; then printf '%s\n' "$slot/$endpoint.sock"; fi
      done
    done
    exit
    ;;
  budget-supabase|expire-supabase)
    if [ "$1" = budget-supabase ]; then
      for service in db auth kong rest; do
        name="supabase_${service}_$project"
        test "$(docker inspect -f '{{index .Config.Labels "com.supabase.cli.project"}}' "$name")" = "$project"
        case "$service" in
          db) cap=384; cpu=0.35 ;;
          kong) cap=192; cpu=0.20 ;;
          *) cap=128; cpu=0.20 ;;
        esac
        docker update --memory="${cap}m" --memory-swap="${cap}m" --cpus="$cpu" "$name"
      done
    else
      test "$#" -eq 2
      project_cli "$2"
      "$cli" stop --workdir "$work" --network-id item136-s1-qa
      containers=$(docker ps -a --filter "label=com.supabase.cli.project=$project" --format '{{.Names}}')
      test -z "$containers"
    fi
    exit
    ;;
  stop|expire-slot|proof)
    case "${2:-}" in a|b) ;; *) exit 2 ;; esac
    slot=$2
    container="item136-s1-gateway-$2"
    if [ "$1" = stop ]; then
      guard_mutation
    elif [ "$1" = expire-slot ]; then
      test "$protopi:$#" = yes:3
      exec 8>"$work/fast-mutation.lock"
      flock 8
      python3 -B "$work/fast_host.py" expired "$slot" "$3" 0
      # The timer cannot stop a different launch occupying the same slot.
      if [ "$(docker inspect -f '{{.Id}}' "$container" 2>/dev/null)" != "$3" ]; then
        docker info --format '{{.ServerVersion}}' >/dev/null
        exit
      fi
    fi
    if [ "$1" = stop ] && ! docker inspect "$container" >/dev/null 2>&1; then
      test "$#" -eq 2 || exit 1
      docker info --format '{{.ServerVersion}}' >/dev/null
      path="$work/$2/gateway.sock"
      if [ -S "$path" ]; then rm -f -- "$path"; fi
      exit
    fi
    scoped_gateway "$container"
    if [ "$1" != proof ]; then
      if [ "$#" -eq 3 ]; then
        printf '%s\n' "$3" | grep -Eq '^[a-f0-9]{64}$'
        test "$(docker inspect -f '{{.Id}}' "$container")" = "$3"
        container=$3
      else
        test -z "${MINION_FIXTURE_TRANSITION:-}"
      fi
      if [ "$1" = expire-slot ] &&
         [ "$(docker inspect -f '{{.State.Running}}' "$container")" = false ]; then
        docker rm "$container"
      else
        docker stop --timeout 40 "$container"
      fi
      path="$work/$2/gateway.sock"
      if [ -S "$path" ]; then rm -f -- "$path"; fi
    else
      test "$(docker inspect -f '{{.State.Running}} {{.HostConfig.NetworkMode}}' "$container")" = 'true none'
      test "$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/bridge"}}{{.Source}}{{end}}{{end}}' "$container")" = "$work/$2"
      running=$(docker inspect -f '{{.Id}} {{.Image}} {{.State.StartedAt}} {{.RestartCount}} {{.State.Pid}}' "$container")
      set -- $running
      identity=$(docker image inspect -f '{{.Os}}/{{.Architecture}} {{index .Config.Labels "org.opencontainers.image.revision"}}' "$2")
      socket_inode=$(python3 -B "$(dirname "$self")/fixture_routes.py" "$work/$slot/gateway.sock" "$5")
      printf '{"container_id":"%s","image_id":"%s","started_at":"%s","restart_count":%s,"platform":"%s","revision":"%s","socket_inode":%s}\n' \
        "$1" "$2" "$3" "$4" "${identity% *}" "${identity#* }" "$socket_inode"
    fi
    exit
    ;;
esac

if [ "$#" -ne 3 ]; then
  echo "usage: $0 a|b LOCAL_IMAGE_ID SOURCE_COMMIT, stop|proof a|b, or inventory" >&2
  exit 2
fi
guard_mutation
slot=$1
image=$2
revision=$3
case "$slot" in a|b) ;; *) exit 2 ;; esac
printf '%s\n' "$image" | grep -Eq '^sha256:[a-f0-9]{64}$'
printf '%s\n' "$revision" | grep -Eq '^[a-f0-9]{40}$'
state="$work/$slot"
test "$(stat -c '%u:%a' "$state")" = "$(id -u):700"
test "$(stat -c '%u:%a' "$state/token")" = "$(id -u):600"
test ! -L "$state/token"
test "$(docker image inspect --format '{{.Id}} {{.Os}}/{{.Architecture}} {{index .Config.Labels "org.opencontainers.image.revision"}}' "$image")" = "$image linux/arm64 $revision"

# Hold a cross-slot lease and also check daemon state if an earlier caller disconnected.
exec 9>"$work/gateway.lock"
flock -n 9
containers=$(docker ps -a --filter label=minion.item=136-s1 --format '{{.Names}}')
test -z "$containers"
limit=768
sum=$((limit * 1048576))
cpu_total=1000000000
test "$(docker ps -a --filter "label=com.supabase.cli.project=$project" --format '{{.Names}}' | wc -l)" -eq 4
for service in db auth kong rest; do
  name="supabase_${service}_$project"
  test "$(docker inspect -f '{{index .Config.Labels "com.supabase.cli.project"}} {{.State.Running}}' "$name")" = "$project true"
  cap=$(docker inspect -f '{{.HostConfig.Memory}}' "$name")
  test "$cap" -gt 0
  test "$(docker inspect -f '{{.HostConfig.MemorySwap}}' "$name")" = "$cap"
  cpu=$(docker inspect -f '{{.HostConfig.NanoCpus}}' "$name")
  test "$cpu" -gt 0
  sum=$((sum + cap))
  cpu_total=$((cpu_total + cpu))
done
test "$sum" -le $((1600 * 1048576))
test "$cpu_total" -le 2000000000
systemctl --user is-active --quiet item136-s1-supabase-expire.timer
if [ "$protopi" = yes ]; then
  test ! -e "$work/engine-draining.json"
  test -f "$work/registered-tunnel.json"
  python3 -B "$engine" slot-reserve
else
  available=$(awk '/^MemAvailable:/{print int($2/1024)}' /proc/meminfo)
  test "$available" -ge $((limit + 512))
  printf 'fixture host budget: aggregate cap=%s bytes, available=%s MiB\n' "$sum" "$available"
fi
test ! -e "$state/gateway.sock"
timer="item136-s1-gateway-$slot-expire"
if [ "$protopi" = no ]; then
  systemd-run --user --quiet --unit "$timer" --on-active=20m \
    --property=RuntimeMaxSec=150s --property=TimeoutStopSec=40s "$self" stop "$slot"
fi
trap 'if ! docker inspect "item136-s1-gateway-$slot" >/dev/null 2>&1; then
  if [ -S "$state/gateway.sock" ]; then rm -f -- "$state/gateway.sock"; fi
  systemctl --user stop "$timer.timer" || true
fi' EXIT

# Only relay sockets and a synthetic token are exposed to the isolated process.
container=$(docker create --rm --init --pull=never \
  --name "item136-s1-gateway-$slot" --label minion.item=136-s1 \
  --network=none --no-healthcheck --cap-drop=ALL --security-opt=no-new-privileges \
  --memory="${limit}m" --memory-swap="${limit}m" --cpus=1 --pids-limit=150 --stop-timeout=40 \
  --read-only --tmpfs /tmp:rw,mode=1777,size=256m --user="$fixture_user" \
  --env HOME=/tmp --env NODE_OPTIONS=--max-old-space-size=640 --env MINION_SKIP_CHANNELS=1 --env CI=true \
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
  ' sh "$slot")
if [ "$protopi" = yes ]; then
  ttl=${MINION_FIXTURE_SLOT_TTL_SECONDS:-1200}
  if ! python3 -B "$work/fast_host.py" arm-expiry "$slot" "$container" "$ttl" ||
     ! systemd-run --user --quiet "$slice_option" --unit "$timer" --on-active="${ttl}s" \
       --timer-property=AccuracySec=1s --property=RuntimeMaxSec=150s --property=TimeoutStopSec=40s \
       "$self" expire-slot "$slot" "$container"; then
    docker rm "$container"
    exit 1
  fi
fi
docker start "$container" >/dev/null
if [ "$protopi" = yes ]; then exec 8>&-; fi
docker logs --follow "$container" &
logs=$!
status=$(docker wait "$container")
wait "$logs" || true
exit "$status"

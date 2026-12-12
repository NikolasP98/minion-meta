#!/bin/sh
# Run from the workstation after the private tunnels and one synthetic slot are live.
set -eu

if [ "$#" -ne 4 ]; then
  echo "usage: $0 BRIDGE_DIR SEED_RECEIPT SLOT OPERATION" >&2
  exit 2
fi
bridge=$(realpath "$1")
seed=$2
slot=$3
operation=$4
printf '%s\n' "$operation" | grep -Eq '^[0-9a-f]{64}$'
case "$slot" in a|b) ;; *) exit 2 ;; esac
test "$(stat -c '%u:%a' "$bridge")" = "$(id -u):700"
origin=http://127.0.0.1:5199
here=$(dirname "$(realpath "$0")")
cookie=$(mktemp "$bridge/cookie-$slot.XXXXXX")
trap 'rm -f "$cookie"' EXIT

jq -e '.project == "minion-hub-item136-s1" and (.fixtures | length == 2)' "$seed" >/dev/null
org=$(jq -er --arg s "$slot" '.fixtures[] | select(.slot == $s) | .org' "$seed")
other=$(jq -er --arg s "$slot" '.fixtures[] | select(.slot != $s) | .org' "$seed")
port=$(jq -er --arg s "$slot" '.fixtures[] | select(.slot == $s) | .port' "$seed")
other_gateway=$(jq -er --arg s "$slot" '.fixtures[] | select(.slot != $s) | .gateway' "$seed")
test "$org" != "$other"
case "$slot:$port" in a:18891|b:18892) ;; *) exit 2 ;; esac

request() {
  curl --silent --show-error --max-time 30 --noproxy '*' --output /dev/null --write-out '%{http_code}' \
    --cookie "$cookie" --cookie-jar "$cookie" --header "Origin: $origin" \
    --header 'Content-Type: application/json' --data-binary "$1" "$origin/$2"
}

test "$(stat -c '%u:%a' "$bridge/live/login-$slot.json")" = "$(id -u):600"
signed_in=$(request "@$bridge/live/login-$slot.json" api/auth/password-login)
test "$signed_in" = 200
denied=$(request "$(jq -nc --arg id "$other" '{orgId:$id}')" api/active-org)
test "$denied" = 403
allowed=$(request "$(jq -nc --arg id "$org" '{orgId:$id}')" api/active-org)
test "$allowed" = 200
denied_token=$(request '{}' "api/servers/$other_gateway/token")
test "$denied_token" = 404
printf '{"operation":"%s","slot":"%s","signin":%s,"ownOrg":%s,"otherOrg":%s,"otherGatewayToken":%s}\n' \
  "$operation" "$slot" "$signed_in" "$allowed" "$denied" "$denied_token"

ITEM136_BROWSER_COOKIE="$cookie" ITEM136_GATEWAY_PORT="$port" \
  browser-harness <"$here/browser-smoke.py"

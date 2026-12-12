#!/bin/sh
set -eu
here=$(dirname "$(realpath "$0")")
exec python3 -B "$here/hub_fixture.py" "$@"

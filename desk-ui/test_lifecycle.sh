#!/usr/bin/env bash
# Offline fixture: no real ps, signal, runtime directory, network or desk commands.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd -P)"
source "$here/../scripts/desk"
[ "$TREE" = "${here%/desk-ui}" ]
RUN="$(mktemp -d "$here/.pid-test.XXXXXX")"
trap 'rm -rf "$RUN"' EXIT
sim_birth='Sat Dec  5 12:00:00 2026'
fixture_cmd="/bin/python3 -B $TREE/desk-ui/server.py"
ps_command() { [ "$1" = 123 ] && echo "$fixture_cmd"; }
born() { [ "$1" = 123 ] && echo "$sim_birth"; }
ps() { echo /bin/python3; }
kill() { fail 'must not signal an unowned PID'; }
remember desk-ui 123 "-B $TREE/desk-ui/server.py"
[ "$(owned desk-ui)" = 123 ]
fixture_cmd='/bin/python3 -B /tmp/other/desk-ui/server.py'
if owned desk-ui; then fail 'wrong tree accepted'; fi
fixture_cmd="/bin/python3 -B $TREE/desk-ui/server.py"
sim_birth='Sat Dec  5 13:00:00 2026'
if owned desk-ui; then fail 'reused PID accepted'; fi
stop_owned desk-ui
[ ! -f "$RUN/desk-ui.pid" ]
printf 'PASS: selected tree, invocation and PID reuse checks\n'

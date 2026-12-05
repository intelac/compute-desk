#!/usr/bin/env bash
# Offline lifecycle: simulated transitions plus one private stdin-waiting child.
# No real TERM, desk processes, ports or shared run/.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd -P)"
source "$here/../scripts/desk"
[ "$TREE" = "${here%/desk-ui}" ]
RUN="$(mktemp -d "$here/.pid-test.XXXXXX")"
trap 'rm -rf "$RUN"' EXIT
args="-B $TREE/desk-ui/server.py"
clean() { [ ! -e "$RUN/desk-ui.pid" ] && [ ! -e "$RUN/desk-ui.owner" ]; }
stop_message() { stop; echo stopped; }
(
sim_birth='Sat Dec  5 12:00:00 2026    '  # BSD ps pads lstart=
fixture_cmd="/bin/python3 $args"
presence=present
on_term=gone
pid_state() { [ "$1" = 123 ] && echo "$presence"; }
ps_command() { [ "$1" = 123 ] && echo "$fixture_cmd"; }
born() { [ "$1" = 123 ] && echo "$sim_birth"; }
ps() { echo /bin/python3; }
kill() {
  echo "$*" >> "$RUN/signals"
  [ "$*" = '-TERM 123' ] || fail 'unexpected signal'
  case "$on_term" in gone) presence=gone ;; uncertain) fixture_cmd='' ;; esac
}
tracked() { [ "$(cat "$RUN/desk-ui.pid")" = 123 ] && [ "$(tail -1 "$RUN/desk-ui.owner")" = "$args" ]; }
uncertain() {
  local output
  if output="$("$@" 2>&1)"; then fail "unexpected success from $*: $output"; fi
  [[ "$output" = *'cannot verify desk-ui'* && "$output" != *stopped* ]] || fail "wrong diagnostic: $output"
  tracked || fail 'removed diagnostic files'
}

remember desk-ui 123 "$args"
[ "$(owned desk-ui)" = 123 ]
fixture_cmd='/bin/python3 -B /other/desk-ui/server.py'
uncertain stop_message
uncertain show_pid desk-ui
uncertain require_absent desk-ui
fixture_cmd="/bin/python3 /other/script $args"
uncertain stop_message
fixture_cmd="/bin/python3 $args"
presence=unknown
uncertain stop_message
presence=present
sim_birth=''
uncertain stop_message
[ ! -e "$RUN/signals" ]
printf 'PASS: live PID with mismatched/unreadable identity blocks stop, status and start; tracking retained\n'

sim_birth='Sat Dec  5 13:00:00 2026'
stop_owned desk-ui
clean
remember desk-ui 123 "$args"
presence=gone
stop_owned desk-ui
clean
[ ! -e "$RUN/signals" ]
printf 'PASS: proven PID reuse and ESRCH clear stale tracking without TERM\n'

presence=present
remember desk-ui 123 "$args"
on_term=uncertain
uncertain stop_message
[ "$(cat "$RUN/signals")" = '-TERM 123' ]
printf 'PASS: ownership lost after verified TERM fails stop; no second signal or cleanup\n'

on_term=gone
[ "$(stop_message)" = stopped ]
clean
[ "$(wc -l < "$RUN/signals" | tr -d ' ')" = 2 ]
printf 'PASS: verified TERM and confirmed exit allow success and cleanup\n'
)

# Verify the OS boundary too, with a harmless child reading our private FIFO.
# Close its only writer to release it (no signal); never launch a UI or listener.
mkfifo "$RUN/input"
cat < "$RUN/input" > /dev/null &
child=$!
exec 3> "$RUN/input"
(
  kill() { echo "$*" >> "$RUN/signals"; fail 'unexpected attempt to signal the child'; }
  remember desk-ui "$child" "$args"
  [ "$(pid_state "$child")" = present ]
  if output="$(stop_message 2>&1)"; then fail "unverified live child reported stopped"; fi
  [[ "$output" = *'cannot verify desk-ui'* && "$output" != *stopped* ]]
  [ "$(cat "$RUN/desk-ui.pid")" = "$child" ] && [ -s "$RUN/desk-ui.owner" ]
  [ "$(pid_state "$child")" = present ]
)
exec 3>&-
wait "$child"
stop_owned desk-ui
clean
[ "$(wc -l < "$RUN/signals" | tr -d ' ')" = 2 ]
printf 'PASS: actual live non-worker PID fails closed; natural exit permits stale cleanup\n'

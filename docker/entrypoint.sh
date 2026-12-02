#!/usr/bin/env bash
# Entrypoint for the model-only benchmark image.
#
# The container starts no desktop, no VNC server and no network listener. Every
# game process is launched by the benchmark for a model episode and is driven
# only through the harness. `install` and `doctor` never call a model.
set -euo pipefail

: "${GAMEBENCH_GAMES_DIR:=/opt/gamebench/games}"
: "${GAMEBENCH_HOME:=/opt/gamebench}"
export GAMEBENCH_GAMES_DIR
export GAMEBENCH_PROVIDER_POLICY="${GAMEBENCH_PROVIDER_POLICY:-$GAMEBENCH_HOME/configs/provider-policy.json}"

source_install_env() {
  if [[ -f "$GAMEBENCH_GAMES_DIR/env.sh" ]]; then
    # shellcheck disable=SC1090
    . "$GAMEBENCH_GAMES_DIR/env.sh"
  fi
}

usage() {
  cat <<'EOF'
usage: gamebench <command> [options]

Commands (game files are never downloaded by the image):
  install [--game NAME ...]   unpack the legally obtained installers mounted at
                              /games into /opt/gamebench/games, verifying each
                              SHA-256 against docker/games.lock.json
  verify                      check which games are already installed
  doctor [--games NAME ...]   check task prerequisites, renderer and assets
  list                        list the registered benchmark tasks
  run [options]               run the task bank; requires --profile and writes
                              episodes plus bank-result.json under /results
  charts [options]            download/verify the pinned osu!mania beatmaps
                              (no song is shipped; see scripts/fetch_osu_charts.py)
  suite <command> [options]   single-task interface (list|doctor|prepare|smoke|run|score)

Typical run:
  docker run --rm -v /path/to/installers:/games:ro \
    -v /path/to/results:/results gamebench:0.2 install
  docker run --rm -v /path/to/installers:/games:ro \
    -v /path/to/results:/results -v $PWD/profile.json:/profile.json:ro \
    gamebench:0.2 run --profile /profile.json --output /results/run-01

The image exposes no desktop or input channel: games are only ever driven by
the benchmark's model loop for evaluation.
EOF
}

command="${1:-help}"
[[ $# -gt 0 ]] && shift || true

case "$command" in
  install)
    python3 "$GAMEBENCH_HOME/scripts/install_games.py" --source /games \
      --dest "$GAMEBENCH_GAMES_DIR" "$@"
    source_install_env
    echo
    echo "Installed games are recorded in $GAMEBENCH_GAMES_DIR/env.sh."
    echo "Run 'gamebench doctor' next; source that file for direct harness use."
    ;;
  verify)
    python3 "$GAMEBENCH_HOME/scripts/install_games.py" --dest "$GAMEBENCH_GAMES_DIR" --verify "$@"
    ;;
  doctor)
    source_install_env
    exec python3 -m integrations.run_bank doctor "$@"
    ;;
  list)
    exec python3 -m integrations.run_bank list "$@"
    ;;
  run)
    source_install_env
    args=("$@")
    if [[ " ${args[*]} " != *" --output "* && " ${args[*]} " != *" --output="* ]]; then
      mkdir -p /results
      args+=("--output" "/results/run-$(date -u +%Y%m%dT%H%M%SZ)")
    fi
    exec python3 -m integrations.run_bank run "${args[@]}"
    ;;
  charts)
    source_install_env
    python3 "$GAMEBENCH_HOME/scripts/fetch_osu_charts.py" "$@"
    ;;
  suite)
    source_install_env
    exec python3 -m integrations.suite "$@"
    ;;
  help|-h|--help)
    usage
    ;;
  *)
    echo "Unknown command: $command" >&2
    usage >&2
    exit 2
    ;;
esac

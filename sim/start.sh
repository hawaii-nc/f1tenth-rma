#!/bin/bash
# One command: the lab's F1TENTH simulator (f1tenth_gym_ros, as set up in Lab 1) with
# the trained RMA controller driving. Then open http://localhost:8080/vnc.html and
# press Connect to watch in RViz.
#
#   ./sim/start.sh                                  # ESP track
#   ./sim/start.sh track:=gbr_tight                 # another track (maps/*_tight)
#   ./sim/start.sh track:=mco_tight view:=car       # camera follows the car
#   ./sim/start.sh adaptation:=none                 # base policy only
#
# Ctrl-C stops the controller and simulator; ./sim/stop.sh shuts the containers down.
# SIM_WS (default ~/sim_ws) is where f1tenth_gym_ros is, or will be cloned, as in Lab 1.
set -e

RMA_REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export RMA_REPO
SIM_WS=${SIM_WS:-$HOME/sim_ws}
GYM_ROS=$SIM_WS/src/f1tenth_gym_ros

# Lab 1, steps 2.1-2.2, if they have not been done on this machine.
if [ ! -d "$GYM_ROS" ]; then
    mkdir -p "$SIM_WS/src"
    git clone https://github.com/f1tenth/f1tenth_gym_ros "$GYM_ROS"
fi
if ! docker image inspect f1tenth_gym_ros >/dev/null 2>&1; then
    (cd "$GYM_ROS" && docker build -t f1tenth_gym_ros -f Dockerfile .)
fi
if [ "${REBUILD:-0}" = 1 ] || ! docker image inspect f1tenth_rma_sim >/dev/null 2>&1; then
    docker build -t f1tenth_rma_sim "$RMA_REPO/sim"
fi

compose=(docker compose -f "$GYM_ROS/docker-compose.yml" -f "$RMA_REPO/sim/docker-compose.yml")
"${compose[@]}" up -d
echo "Simulator display: http://localhost:8080/vnc.html (press Connect)"

tty=()
[ -t 0 ] || tty=(-T)
exec "${compose[@]}" exec "${tty[@]}" -e HOST_UID="$(id -u)" -e HOST_GID="$(id -g)" sim \
    bash /f1tenth-rma/sim/run_in_container.sh "$@"

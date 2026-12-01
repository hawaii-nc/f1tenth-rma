#!/bin/bash
# Shut down the simulator containers started by sim/start.sh.
RMA_REPO=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export RMA_REPO
GYM_ROS=${SIM_WS:-$HOME/sim_ws}/src/f1tenth_gym_ros
docker compose -f "$GYM_ROS/docker-compose.yml" -f "$RMA_REPO/sim/docker-compose.yml" down

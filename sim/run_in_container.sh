#!/bin/bash
# Inside the sim container: build rma_deploy_pkg next to the simulator, make sure the
# tracks exist, then start the simulator and the controller. Arguments go to sim_launch.py.
set -e
source /opt/ros/foxy/setup.bash
source /sim_ws/install/local_setup.bash

mkdir -p /rma_ws
(cd /rma_ws && colcon build --symlink-install --base-paths /f1tenth-rma/src/rma_deploy_pkg \
    > /tmp/rma_build.log 2>&1) || { cat /tmp/rma_build.log; exit 1; }
source /rma_ws/install/local_setup.bash

# Files written to the mounted repository belong to the host user, not root.
give_back() {
    [ -n "$HOST_UID" ] && chown -R "$HOST_UID:${HOST_GID:-$HOST_UID}" /f1tenth-rma/maps /f1tenth-rma/sim_logs 2>/dev/null || true
}
trap give_back EXIT

if [ ! -f /f1tenth-rma/maps/esp_tight.yaml ]; then
    echo "Building the scaled tracks (tools/prepare_tracks.py)..."
    python3 /f1tenth-rma/tools/prepare_tracks.py || echo "Some tracks could not be downloaded; the four in maps/ are ready."
fi
mkdir -p /f1tenth-rma/sim_logs
give_back

ros2 launch rma_deploy_pkg sim_launch.py track:=esp_tight "$@"

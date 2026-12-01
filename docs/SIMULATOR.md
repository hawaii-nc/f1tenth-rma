# Running the controller in the F1TENTH simulator

The trained controller runs in the same simulator as the unlv-f1 labs, [f1tenth_gym_ros](https://github.com/f1tenth/f1tenth_gym_ros): the car and track in RViz, in a browser tab through noVNC. Its physics is f1tenth_gym at commit 4fdb9c7, the same code the policies were trained in. Use it to watch the controller drive, and to check changes to the ROS 2 node (`src/rma_deploy_pkg`) before taking them to the car.

![The controller driving the ESP track in the simulator](images/sim_esp.png)

## Quick start

You need Docker with the compose plugin (Lab 1, section 2).

```bash
./sim/start.sh
```

Then open http://localhost:8080/vnc.html and press Connect. The seed-0 base policy and adaptation module drive the ESP track with the braking probe on.

If you have done Lab 1 on this machine, the script reuses `~/sim_ws/src/f1tenth_gym_ros` and the `f1tenth_gym_ros` image. Otherwise it clones and builds them as Lab 1 does. Either way it adds one image on top, `f1tenth_rma_sim` (the same image plus PyTorch), mounts this repository at `/f1tenth-rma` in the sim container, builds `rma_deploy_pkg` there and launches. The first run takes 10–15 minutes; after that, a few seconds.

Other runs:

```bash
./sim/start.sh track:=gbr_tight          # another track
./sim/start.sh track:=mco_tight view:=car # camera behind the car instead of the whole track
./sim/start.sh seed:=2                    # the seed-2 models
./sim/start.sh adaptation:=none           # base policy alone, nominal grip belief
```

Ctrl-C stops the controller and simulator. The containers keep running, as in the labs; `./sim/stop.sh` shuts them down. Each run writes `sim_logs/<time>_<track>.csv`, the node's per-step log with the same columns as on the car (`analysis/real_car/` reads it).

Tracks are the `*_tight` maps in `maps/`, which the policies were trained on. The container builds them with `tools/prepare_tracks.py` on its first start: the four in `maps/` plus ten downloaded from f1tenth_racetracks.

If the car hits a wall it stops, as in the labs. Use **2D Pose Estimate** in RViz to put it back on the track.

## The lab way, two terminals

The same thing by hand, in the Lab 2 and 3 pattern.

1. Mount this repository into the sim container by adding a line under `volumes:` in `~/sim_ws/src/f1tenth_gym_ros/docker-compose.yml`, then `docker compose up`:

   ```yaml
       volumes:
         - .:/sim_ws/src/f1tenth_gym_ros
         - /home/<you>/f1tenth-rma:/f1tenth-rma
   ```

2. In the sim container (`docker exec -it f1tenth_gym_ros-sim-1 /bin/bash`), once per container:

   ```bash
   pip3 install torch==2.1.2 --index-url https://download.pytorch.org/whl/cpu
   source /opt/ros/foxy/setup.bash && source /sim_ws/install/local_setup.bash
   mkdir -p /rma_ws && cd /rma_ws
   colcon build --base-paths /f1tenth-rma/src/rma_deploy_pkg
   python3 /f1tenth-rma/tools/prepare_tracks.py
   ```

3. Terminal 1: the simulator. To use one of this repository's tracks, set `map_path` in `/sim_ws/src/f1tenth_gym_ros/config/sim.yaml` to `/f1tenth-rma/maps/esp_tight` (and `sx`, `sy`, `stheta` to a point on the track), then rebuild `/sim_ws` with `colcon build` as in Lab 2, section 1-6.

   ```bash
   ros2 launch f1tenth_gym_ros gym_bridge_launch.py
   ```

4. Terminal 2: the controller.

   ```bash
   source /opt/ros/foxy/setup.bash && source /rma_ws/install/local_setup.bash
   export RMA_REPO=/f1tenth-rma PYTHONPATH=/f1tenth-rma/src/f1tenth_research:$PYTHONPATH
   ros2 launch rma_deploy_pkg sim_launch.py
   ```

`sim_launch.py` without `track:=` starts only the controller and expects the simulator to be running already, like `aeb_pkg/sim_launch.py` in Lab 3. With `track:=` it also starts the simulator on that track, with the car on the start line. Its other arguments (checkpoints, seed, probe, cautious start, log path) are listed at the top of the file.

## What this simulator does and does not show

- The physics is f1tenth_gym's stock single-track model at nominal grip, and `/ego_racecar/odom` is the simulator's true speed and yaw rate. The deployable models were trained with the friction-circle tire and the car's sensing (wheel odometry, kinematic yaw rate), so this is a check that the node and models drive, not a grip experiment. Grip experiments use `tools/` and `experiments/` ([REPRODUCE.md](REPRODUCE.md)), where the tire model and grip are set per episode.
- The simulator steps in real time (100 Hz) and the node runs on wall-clock time, so the controller only behaves as trained if the computer keeps up. Check with `ros2 topic hz /drive`. On the 4-core machine used to set this up (no GPU, RViz rendering on the CPU), the node ran at about 54 Hz and drove cleanly. Opening a second RViz window slowed it further, and on three of four tracks the car then hit a wall within seconds. If the rate is well below 100 Hz, close other programs before reading anything into a crash.

Example run on ESP (seed 0, default settings): 129 m in 53 s, 2.5 m/s on average, up to the 3 m/s cap on the straights, no contact with the walls.

With `view:=car` the camera follows the car:

![Following the car on MCO](images/sim_mco_car.png)

## Files

| File | Role |
|---|---|
| `sim/start.sh`, `sim/stop.sh` | Start and stop everything from the host |
| `sim/Dockerfile` | `f1tenth_rma_sim`: the lab's `f1tenth_gym_ros` image plus PyTorch |
| `sim/docker-compose.yml` | Used with the lab's compose file: swaps in that image and mounts this repository |
| `sim/run_in_container.sh` | Builds `rma_deploy_pkg` in the sim container, builds the tracks if needed, launches |
| `src/rma_deploy_pkg/launch/sim_launch.py` | The controller, and with `track:=` the simulator (the same nodes as `gym_bridge_launch.py`, with this track's map, start pose and RViz view) |

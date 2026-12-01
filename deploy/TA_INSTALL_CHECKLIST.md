# RMA Deployment: Install Checklist (VADER, L4T R35.4.1 = JetPack 5.1.2, Python 3.8)

## What this is
A trained reinforcement-learning policy that drives the car autonomously using only
LiDAR (108 beams) and odometry. It needs no map, GPS or raceline, so it works on any
track shape, including the cardboard track.

## 1. PyTorch (already done on VADER: torch 2.1.0, user install)
NVIDIA's JetPack 5.1.x / Python 3.8 wheel: https://forums.developer.nvidia.com/t/pytorch-for-jetson/72048
    pip3 install torch-<version>-cp38-cp38-linux_aarch64.whl
    python3 -c "import torch; print(torch.__version__)"

## 2. numpy, slam_toolbox (already present on VADER)
    python3 -c "import numpy; print(numpy.__version__)"

## 3. Copy both packages + models (from a laptop with this repo)
    scp -r src/f1tenth_research src/rma_deploy_pkg USER@vader:~/rma_deploy_ws/src/
    ssh USER@vader mkdir -p ~/rma_deploy_ws/runs
    scp -r runs/real_phase1_seed0 runs/real_phase2_slipdr_seed0 USER@vader:~/rma_deploy_ws/runs/
(seeds 1 and 2 are the same kind of model: copy them too to repeat trials with another seed, RMA_SEED=1.)
    scp deploy/start_rma.sh deploy/start_rma_noadapt.sh deploy/trial_helpers.sh deploy/joy_manager.py \
        tools/real_car/probe_maneuver_node.py USER@vader:~/

## 4. Build (no PYTHONPATH workaround needed any more)
    cd ~/rma_deploy_ws
    colcon build --packages-select f1tenth_research rma_deploy_pkg
    source install/local_setup.bash

## 5. Test launch (SECURE THE CAR FIRST: wheels off the ground or held in place)
    ros2 launch f1tenth_unlv_veh stack_aeb_launch.py           # terminal 1 (July 2026 setup)
    ~/start_rma_noadapt.sh                                       # terminal 2: base policy only (probe on)
July 2026: hold R2 to engage autonomous control; release it (or hold L1) if anything looks wrong.
Lab 3 (Feb 2026) instead documents `stack_launch.py` with R1 held for autonomous and L1 for manual,
and says that under `stack_aeb_launch.py` /drive overrides manual control. Confirm with the lab
which one gives a dead-man on VADER now, and test it with the wheels off the ground
(docs/PROCEDURE.md, section 7.3).

## 6. With adaptation (φ)
    ~/start_rma.sh          # real_phase1_seed0 + real_phase2_slipdr_seed0, braking probe on, 100 Hz
The node has not run on hardware since it was changed to 100 Hz with the probe: first run on the stand.
During a probe the speed command drops by 1 m/s for 0.1 s every 0.5 s on straights; that is expected.

## Notes
- The policy caps speed at 3.0 m/s, which is safe for the tight cardboard track.
- Observation: 113-D (5 base signals + 108 LiDAR beams).
- Per-step log: ~/rma_data.csv (override with RMA_LOG=...). See deploy/trial_helpers.sh for the trial workflow.
- Check the L4T version with: cat /etc/nv_tegra_release
- The start scripts run the node with `ros2 run rma_deploy_pkg rma_deployment_node`, so they work
  with packages built before or after rma_deploy_pkg gained its setup.cfg (Dec 2026).
- The whole path from a new account to trials: docs/PROCEDURE.md.

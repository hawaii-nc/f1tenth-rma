# Procedure: from a new account to experiments on VADER

This is the step-by-step path for the students continuing the project (Prof. Modekurthy introduced Kyle Rainey and Enrique Duran Del Cid on Nov 24, 2026, to run the code on the car). It follows the setup the UNLV F1TENTH labs already use: the [unlv-f1](https://github.com/unlv-f1) labs, the f1tenth_gym_ros simulator from Lab 1, and the `f1tenth_unlv_veh` car stack from Lab 3. It also follows what was done on VADER in summer 2026.

Each step says how it was checked. The last full pass was on December 1, 2026, from a fresh checkout on a 4-core machine with no GPU.

## 0. People, places, accounts

| Who | For what |
|---|---|
| Prof. Prashant Modekurthy | Advisor: research direction and the experiments to run |
| Ederic Oytas | Lab and cars: lab-computer accounts, user accounts on the cars, software installs on the cars, car Wi-Fi |
| Kyle Rainey, Enrique Duran Del Cid | Running the experiments on the car |
| Nathan Chong | Wrote the code; happy to go over it |

- **Lab:** the RC track area, TBE B150. The Dell there was used for training. Leave a note on it while a job runs, and switch off the power strip when you leave.
- **Car:** VADER. It is a Traxxas-based F1TENTH car with a Jetson on L4T R35.4.1 (JetPack 5.1.2), running Ubuntu 20.04, ROS 2 Foxy and Python 3.8. Details: [HARDWARE.md](HARDWARE.md).
- **Ask for, before you start:**
  - A lab-computer account (Ederic).
  - A user account on VADER, and the car network's Wi-Fi details (Ederic, as in Lab 3, section 2-2).
  - PyTorch on your car user. The car has no internet on campus, so Ederic installs it. In July 2026 he installed torch 2.1.0 on Nathan's user; it is a per-user install.
  - Write access to this repository, if you will push (ask Nathan).

## 1. Background

What Prof. Modekurthy sent when the project started:

- **Labs** ([unlv-f1](https://github.com/unlv-f1)): Lab 1 (ROS 2 and the simulator in Docker), Lab 2 (transforms, `sim.yaml`), and Lab 3 (AEB, and Part 2: getting onto the car with SSH, NoMachine and `scp`, and running the stack). The steps below assume Labs 1–3. Lab 4 or 5 (wall following, follow the gap) is a useful warm-up for running a LiDAR controller on the car; the rest are not needed here.
- **Course:** https://roboracer.ai, https://github.com/f1tenth, and the [lecture videos](https://www.youtube.com/playlist?list=PL7rtKJAz_mPdFDJtufKmqfWRNu55s_LMc). Of his Autonomous Racing slides, the most relevant are Vehicle States/Dynamics (the tire model behind "grip"), Pure Pursuit (the expert the policy imitates), Raceline Optimization (where the track files come from) and AEB (safety on the car).
- **Reading list (June 8, 2026):**
  - Evans et al. 2023, comparing deep RL architectures for autonomous racing.
  - Tătulea-Codrean et al. 2020, learning and MPC on the F1/10 platform.
  - Evans et al. 2024, the F1TENTH survey and benchmarks.
  - Zhang et al. 2025, the RMA quadcopter controller this project adapts.
- **Simulator:** the May 27 email suggested OpenAI Gym or Gazebo. The car model and tracks the labs use are in f1tenth_gym, through f1tenth_gym_ros. That is the simulator here too, for training as well as for watching the car drive.

Then read, in this order: the [README](../README.md), the summary at the top of [RESULTS_NOV2026.md](RESULTS_NOV2026.md), [SIM_TO_REAL.md](SIM_TO_REAL.md), and [REAL_CAR_PROBE_PLAN.md](REAL_CAR_PROBE_PLAN.md).

## 2. The baseline

Start every experiment from these, and say in the write-up which of them you changed.

| Piece | Baseline | Where |
|---|---|---|
| Simulator physics | f1tenth_gym at commit 4fdb9c7 (the same commit the f1tenth_gym_ros image installs), with the saturating friction-circle tire for training and evaluation | `envs/real_env.py`, `envs/tire_models.py` |
| Tracks | 13 `*_tight` tracks, each at its own scale (35–70%) | `tools/prepare_tracks.py` |
| Sensing model | The car's sensing: wheel-odometry speed, kinematic yaw rate, commanded steering, 40 Hz LiDAR | `sensors.model: car`, [SIM_TO_REAL.md](SIM_TO_REAL.md) |
| Base policy π | `runs/real_phase1_seed{0,1,2}/final.pt` | [runs/README.md](../runs/README.md) |
| Adaptation module φ_DR | `runs/real_phase2_slipdr_seed{0,1,2}/final.pt` (seed 0 is the default everywhere) | same |
| Grip probe | Braking, −1.0 m/s for 0.1 s every 0.5 s while \|steer\| < 0.15, with the cautious start | node defaults, `--probe 1` |
| Controller loop | 100 Hz, steering limit 0.4189 rad, speed cap 3 m/s, footprint margin 0.10 m | `src/rma_deploy_pkg` |
| Comparisons | Blind (base policy, nominal grip belief, probe on); Blind with a speed cap matched to φ; Oracle (true physics, simulation only) | `experiments/`, `tools/speed_matched_test.py` |
| Published numbers | README results table; per-run data in `results/retrain_nov2026/` | [RESULTS_NOV2026.md](RESULTS_NOV2026.md) |

## 3. Workstation

On the lab Dell or your own Linux machine: install Docker with the compose plugin, as in Lab 1, section 2. Then:

```bash
git clone https://github.com/hawaii-nc/f1tenth-rma.git ~/f1tenth-rma
```

## 4. Watch the controller drive in the simulator

The same simulator as Lab 1. If you have done Lab 1, this reuses `~/sim_ws/src/f1tenth_gym_ros` and its image.

```bash
cd ~/f1tenth-rma
./sim/start.sh                         # then open http://localhost:8080/vnc.html and press Connect
./sim/start.sh track:=gbr_tight        # another track
./sim/stop.sh                          # when done
```

The two-terminal lab workflow (edit `sim.yaml` as in Lab 2, run `gym_bridge_launch.py`, then `ros2 launch rma_deploy_pkg sim_launch.py`) is in [SIMULATOR.md](SIMULATOR.md).

*Checked (Dec 1, 2026):* `./sim/start.sh` on ESP drove 129 m in 53 s, up to the 3 m/s cap, with no wall contact. The two-terminal version (`sim.yaml` edited as in Lab 2, `gym_bridge_launch.py`, then the controller started on its own) drove cleanly for 68 s.

**Watch the control rate.** The node must run close to 100 Hz (`ros2 topic hz /drive`). On a busy machine it drops, and the car then crashes for that reason alone. On the check machine, at about 14 Hz (with two other jobs running) the car hit a wall after 12 s.

## 5. Check that your setup reproduces a published number

This is the most important check before any new experiment: same code, checkpoints and simulator commit give the same episodes. Two routes ([REPRODUCE.md](REPRODUCE.md), section 0):

- **A.** Your own Python with the simulator on `PYTHONPATH`. All published results were made this way.
- **B.** The Docker image `docker/Dockerfile`: ROS 2 Foxy and Python 3.8, as on the car.

```bash
cd ~/f1tenth-rma
# route A
pip install -r requirements-dev.txt -c constraints.txt numba "gym==0.26.2" pillow pyglet
git clone https://github.com/f1tenth/f1tenth_gym.git ../f1tenth_gym && git -C ../f1tenth_gym checkout 4fdb9c7
export PYTHONPATH=$PWD/../f1tenth_gym/gym:$PWD/src/f1tenth_research OMP_NUM_THREADS=1
python -m pytest -q tests                  # 83 passed, none skipped
python tools/prepare_tracks.py             # the 13 *_tight tracks (+ Zandvoort, unused)
python experiments/e1_e2_calibration.py -n 100 --grips 0.4 --n-boot 0 \
    --phase1 runs/real_phase1_seed0/final.pt --phase2 runs/real_phase2_slipdr_seed0/final.pt \
    --config configs/real_phase2_probe.yaml --tire-model friction_circle --out /tmp/repro
python tools/compare_runs.py /tmp/repro results/retrain_nov2026/real/slipdr/seed0/nominal/e1_e2/run

# route B: build once, then run the same commands (with python3) inside the container
docker build -t f1tenth-rma -f docker/Dockerfile .
docker run --rm -it -v $PWD:/f1tenth-rma -e OMP_NUM_THREADS=1 f1tenth-rma
```

The published-cell check takes about 10 minutes on one core.

*Checked (Dec 1, 2026):*

| Route | Tests | Published cell (crashes of 100, μ = 0.4) | Episodes |
|---|---|---|---|
| A: Python 3.13, versions pinned by `constraints.txt` | 83 passed, none skipped | Blind 86, Oracle 2, φ 41: same as published | 300 of 300 identical in every column |
| B: Docker, Python 3.8, numpy 1.22, torch 2.1 | 83 passed | Blind 86, Oracle 2, φ 41: same as published | 300 of 300 with the same outcome and length; 242 identical in every column (the rest differ only in the last digits of floating-point columns) |

Use route A when you need bit-for-bit agreement with `results/`; it needs the exact versions in `constraints.txt` (with newer torch or numpy, a few episodes end differently). Route B gives the same results and matches the car's Python. Route B needed two fixes to `docker/Dockerfile` (December 2026): before them, the simulator was not importable inside the image and pytest ran ROS's old copy.

## 6. Train (only when you change something)

Each suite in `tools/` trains whatever checkpoint is missing, evaluates, and can be resumed. Run long jobs in tmux, as on the lab machine.

```bash
QUICK=1 bash tools/retrain_all.sh          # smoke run of every stage, ~30 min on 4 cores: run this first
tmux new -s slipdr 'bash tools/slipdr_suite.sh 2>&1 | tee runs/slipdr.log'   # retrain φ_DR, ~1.5 h per seed on 4 cores
```

*Checked (Dec 1, 2026):* the smoke run went through every stage, from pre-flight tests through Phase 1, Phase 2, the experiments and the tire-robustness runs. It took about 30 minutes on 4 cores shared with other jobs; its output goes to `runs/quick_*` and `results/quick/`, both ignored by git.

Before a long run, do the checks at the end of [RETRAINING.md](RETRAINING.md). Before running an experiment, write its prediction and pass/fail threshold into [PREREGISTRATION_NOV2026.md](PREREGISTRATION_NOV2026.md) and commit it. Every experiment so far was registered this way, and the results rely on it.

## 7. On the car

The car steps follow Lab 3, Part 2. Read it first, then [STAGE1_RUN_SHEET.md](STAGE1_RUN_SHEET.md).

### 7.1 Get on the car

Join the car's Wi-Fi. Then `ssh <user>@vader`, or use NoMachine (only one person at a time). Your workspace is `~/ws` as in the labs. This project's packages go in a separate `~/rma_deploy_ws`, so that rebuilding them never touches the stack.

### 7.2 Copy and build (once per code or model change)

From your machine, in `~/f1tenth-rma`:

```bash
ssh <user>@vader mkdir -p rma_deploy_ws/src rma_deploy_ws/runs
scp -r src/f1tenth_research src/rma_deploy_pkg <user>@vader:~/rma_deploy_ws/src/
scp -r runs/real_phase1_seed0 runs/real_phase2_slipdr_seed0 <user>@vader:~/rma_deploy_ws/runs/
scp deploy/start_rma.sh deploy/start_rma_noadapt.sh deploy/trial_helpers.sh deploy/joy_manager.py \
    tools/real_car/probe_maneuver_node.py <user>@vader:~/
```

On the car:

```bash
python3 -c "import torch; print(torch.__version__)"     # 2.1.0 on VADER; if missing, ask Ederic (section 0)
cd ~/rma_deploy_ws && colcon build --packages-select f1tenth_research rma_deploy_pkg
```

*Checked (Dec 1, 2026)* in a ROS 2 Foxy container standing in for the car (no Jetson):
- These exact steps built both packages, and `~/start_rma.sh` loaded the seed-0 models on `ROS_DOMAIN_ID=20` and drove the lab simulator for 68 s without contact.
- The Stage 1 node (`probe_maneuver_node.py`) and its analysis ran end to end against the simulator. Two trials: 0.1 s pulse, odometry 1.50 → 0.73 m/s and back to 1.49.
- The node's tests pass with the car's Python 3.8, numpy 1.17.4 and torch 2.1.

None of this has run on VADER itself yet.

### 7.3 Stack and safety: confirm before the first run

Two sources disagree on which launch file and button let `/drive` move the car:

| Source | Launch | Autonomous | Manual |
|---|---|---|---|
| Lab 3, Part 2 (Feb 2026) | `ros2 launch f1tenth_unlv_veh stack_launch.py` | hold R1 (right bumper) | hold L1 |
| Lab 3, `stack_aeb_launch.py` | `ros2 launch f1tenth_unlv_veh stack_aeb_launch.py` | `/drive` overrides manual control | (overridden) |
| July 2026 trials ([TA_INSTALL_CHECKLIST.md](../deploy/TA_INSTALL_CHECKLIST.md)) | `stack_aeb_launch.py` | hold R2 | release R2 or hold L1 |

The controller publishes `/drive` all the time. With a learned policy, the safety driver must be able to stop it by letting go of a button. Before the first run, ask Ederic which launch file on VADER's current `f1tenth_unlv_veh` does that. Then check it with the wheels off the ground: start the stack and `~/start_rma_noadapt.sh`, and confirm the wheels turn only while the button is held. This is the "Dead-man" row of the Stage 1 run sheet. If the steering is reversed, relaunch the stack with `manual_steer_axis:=2` (Lab 3, section 2-5).

### 7.4 Stage 1: the braking-probe test (no learned policy)

Everything in the probe results is from simulation. Stage 1 checks the assumption the method rests on: does the real car's wheel response to a braking pulse reveal grip? Follow [STAGE1_RUN_SHEET.md](STAGE1_RUN_SHEET.md): one session, about 2 hours, three tire conditions (bare, duct tape, electrical tape). The prediction is already written down (`results/retrain_nov2026/real/probe_test_sim/`). Analyse with `tools/real_car/analyze_probe_trials.py`.

### 7.5 Controller trials

```bash
source ~/trial_helpers.sh
new_material                    # fresh logs for this tire condition
~/start_rma_noadapt.sh          # non-adaptive baseline (probe on), or:
~/start_rma.sh                  # policy + φ_DR (RMA_SEED=1 or 2 for the other seeds)
start_trial; ...; end_trial cw 1 pass
finish_material electrical
```

Copy the logs back with `scp '<user>@vader:~/rma_*.csv' ~/vader_logs/`. Analyse them with `analysis/real_car/tire_stats.py` ([REPRODUCE.md](REPRODUCE.md), section 6). On-car logs are not committed; archive them on the lab drive.

## 8. What the advisor asked for

From his emails (Oct 5, Oct 31 and Nov 24, 2026):

1. **More experimental results, above all on the real car.** Stage 1, then controller trials (sections 7.4–7.5). The timeline is in [HANDOFF.md](HANDOFF.md).
2. **Train with the corrected scripts.** Done in November 2026: everything in `runs/` comes from the fixed pipeline ([RETRAINING.md](RETRAINING.md)).
3. **Look into better tire models.** The friction-circle tire is implemented and used. A Pacejka-type tire (for example from Gym-Khana) is the next option ([SIM_FIDELITY.md](SIM_FIDELITY.md)).
4. **If the simulated tires are not representative,** learning on the fly on the real car to avoid losing grip could be a contribution of its own. Stage 1 is the first measurement that decides this.
5. **Kyle and Enrique run the code on the car.** This document and a walkthrough with Nathan are the way in.

The ordered task list is in [HANDOFF.md](HANDOFF.md), "Priorities".

## Appendix: software on VADER (July 5, 2026)

From Ederic's `pip freeze` and `ros2 pkg list` on the car:

- **Python:** torch 2.1.0 (NVIDIA build, per user), numpy 1.17.4, scipy 1.3.3, PyYAML 5.3.1, transforms3d 0.4.2, range-libc.
- **ROS 2:** `f1tenth_stack`, `f1tenth_unlv_veh`, `vesc`/`vesc_ackermann`/`vesc_driver`, `urg_node` (Hokuyo), `joy`/`joy_teleop`, `ackermann_mux`, `particle_filter`, `slam_toolbox`, `nav2_map_server`.

The node's own tests (node, shield, checkpoint loading) pass with Python 3.8, numpy 1.17.4 and torch 2.1. Check with `cat /etc/nv_tegra_release`, `pip3 freeze` and `ros2 pkg list` whether this has changed. An Orin AGX upgrade was ordered in July 2026, and a new Jetson means a new JetPack and PyTorch wheel.

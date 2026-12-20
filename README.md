# F1TENTH grip adaptation: Rapid Motor Adaptation with an active braking probe

Code, trained models and raw results for teaching an F1TENTH car to sense tire grip and slow down on its own: training in simulation, evaluation, and the ROS 2 node for the lab's car (VADER).

Started by Nathan Chong (University of Hawaiʻi at Mānoa) with Prof. Venkata Prashant Modekurthy (University of Nevada, Las Vegas) through the NSF REU Site in Smart Cities at UNLV (Award #2349616), summer and fall 2026.

New to the project? Follow [docs/PROCEDURE.md](docs/PROCEDURE.md) (from a new account to experiments on the car), with [docs/HANDOFF.md](docs/HANDOFF.md) for the current state and priorities.

## Overview

Rapid Motor Adaptation (RMA) infers hidden physical parameters, such as tire grip, from a robot's recent motion. We find that in an F1TENTH simulator this does not work as usually trained. When the car's actions are kept independent of grip, half a second of motion history carries no information about grip (R² ≈ 0 for linear, friction-circle and brush tire models), because the car drives well inside its friction limit. Adaptation modules that appear to work are reading the expert's own driving or simply driving slowly; a non-adaptive car with a speed limit matches them.

A brief active probe fixes this. A 0.1 s speed pulse on straights asks the tires for more than low grip can deliver, and grip becomes readable (R² 0.89–0.93). With the probe, the adaptive controller tracks an oracle's speed at every grip level, and no fixed speed limit we tested matches it on both speed and safety: a limit that is as safe at low grip costs 0.4–0.6 m/s at high grip. The result holds with the car's actual sensing (wheel-odometry speed, kinematic yaw rate, 40 Hz LiDAR) and a braking probe, and after randomizing the wheel-slip model in training.

All results are from simulation. The real-car test of the probe has not been run yet; the protocol is in [docs/REAL_CAR_PROBE_PLAN.md](docs/REAL_CAR_PROBE_PLAN.md). Hypotheses and pass/fail thresholds were written into [docs/PREREGISTRATION_NOV2026.md](docs/PREREGISTRATION_NOV2026.md) before the runs they cover; the few analyses added after seeing data are labelled there as post hoc. Failed checks are reported alongside the ones that passed.

## Terms

| Term | Meaning |
|---|---|
| π | The driving policy: 108 LiDAR ranges and 5 motion signals in, steering and speed out |
| z | What the policy is told about the physics: grip, mass, inertia, steering and drive scale, and steering and drive delay, encoded as 8 numbers |
| φ | The adaptation module: estimates z from the last 0.5 s of observations and actions, so the car never needs the true values |
| Oracle | π given the true z. Only possible in simulation; the upper bound |
| Blind | π given nominal z (full grip) all the time: no adaptation |
| Matched Blind | Blind with a speed limit set so its measured speed equals φ's at full grip; tests "is φ better than just driving slower?" |
| μ | Tire grip (friction coefficient): 1.0 is bare rubber on concrete, 0.4 is slippery |
| Probe | A 0.1 s speed pulse on straights (+2 m/s in Q, −1 m/s braking in R) that pushes the tires toward their limit so grip shows in the motion |
| Q, R | The two probe configurations: Q has ideal sensors, R has the car's actual sensing and a braking probe |
| DR, φ_DR | Domain randomization; φ_DR is φ trained over randomized wheel-slip models (the model for the car) |
| Cautious start | Act as if grip is low until the first probe has been seen |
| Amendment | A dated addition to the pre-registration, committed before the experiment it covers |

## Simulator

The trained controller runs in the F1TENTH simulator used in the unlv-f1 labs (f1tenth_gym_ros), through the same ROS 2 node that runs on the car. With Docker installed:

```bash
./sim/start.sh                       # then open http://localhost:8080/vnc.html
./sim/start.sh track:=gbr_tight      # any of the training tracks in maps/
```

| | |
|---|---|
| ![ESP](docs/images/sim_esp.png) | ![GBR](docs/images/sim_gbr.png) |
| ![MCO](docs/images/sim_mco.png) | ![Silverstone](docs/images/sim_silverstone.png) |

Setup, the two-terminal lab workflow, and what the simulator does and does not test: [docs/SIMULATOR.md](docs/SIMULATOR.md).

## Results

Crash rate at grip μ = 0.4, 100 paired episodes per cell, three training seeds. "Matched Blind" is the non-adaptive policy with a speed limit set so that its measured speed equals the adaptive controller's.

| Configuration | Adaptive (φ) | Matched Blind | Oracle | Grip R² of φ |
|---|---|---|---|---|
| Ideal sensors, speed probe (Q) | 0.02–0.08 | 0.33–0.47 | 0.00–0.06 | 0.89–0.93 |
| Car sensors, braking probe, racing expert (R) | 0.28–0.39 | 0.84–0.86 | 0.00–0.09 | 0.84–0.87 |
| R with wheel-slip randomization and a cautious start | 0.18–0.27 | — | 0.00–0.09 | 0.79–0.84 |

Further results (slip-model robustness, held-out tracks, the memory, probe-rate and cold-start tests) are in [docs/RESULTS_NOV2026.md](docs/RESULTS_NOV2026.md). Each table there links to its raw data in `results/retrain_nov2026/`.

![Crash rate against grip for Oracle, adaptive φ and Blind, ideal sensors (left) and car sensors with the braking probe (right)](docs/figures/crash_vs_grip.png)

| Result | Data in `results/retrain_nov2026/` | Produced by |
|---|---|---|
| No grip information without excitation | see RESULTS §4 | `tools/phi_diagnostic.py` |
| Standard RMA fails | `linear/`, `p2_friction_circle/`, `robustness_fc/` | `tools/retrain_all.sh`, `tools/remedies_suite.sh`, `tools/robustness_suite.sh` |
| Configuration Q (ideal sensors, speed probe); figure above, left | `probe/seed{0,1,2}/` | `tools/probe_suite.sh` |
| Speed-limit frontier (`docs/figures/speed_limit_frontier.png`) | `probe/seed0/cap_sweep_*`, `probe/seed*/speed_matched_measured/` | `tools/cap_sweep.sh`, `tools/speed_matched_test.py` |
| Configuration R (car sensors, braking probe); figure above, right | `real/seed{0,1,2}/` | `tools/real_suite.sh` |
| Wheel-slip robustness (`docs/figures/slip_robustness.png`) | `real/robustness/slip_*`, `real/slipdr/` | `tools/real_robustness.sh`, `tools/slipdr_suite.sh` |
| Grip R² by configuration (`docs/figures/grip_readability.png`) | `*/e5/` of the runs above | `experiments/e5_signal.py` |
| Memory and probe-rate tests | `real/amendment11/` | `tools/amendment11_suite.sh` |
| Cold start | `real/amendment12/` | `tools/amendment12_suite.sh` |
| Grip margin and retraining tests | `real/amendment13/` | `tools/amendment13_suite.sh` |
| Real-car probe test, simulated prediction | `real/probe_test_sim/` | `tools/real_car/simulate_probe_trials.py` |
| July 2026 real-car pilot | trial logs on the lab machine | `analysis/real_car/tire_stats.py` |

Every run directory contains `episodes.csv`, `summary.json` and `provenance.json` (git commit, library versions, SHA-256 of the checkpoints). Statistics come from `tools/stats.py`: Wilson intervals, episode bootstrap, exact McNemar tests on paired episodes, and Holm correction.

## Requirements

```bash
pip install -r requirements-dev.txt -c constraints.txt numba "gym==0.26.2" pillow pyglet
git clone https://github.com/f1tenth/f1tenth_gym.git ../f1tenth_gym
git -C ../f1tenth_gym checkout 4fdb9c7
export PYTHONPATH=$PWD/../f1tenth_gym/gym:$PWD/src/f1tenth_research
python tools/prepare_tracks.py        # builds the 13 scaled tracks
python -m pytest -q tests             # 83 tests
```

A Docker image matching the car's Python 3.8 environment is in `docker/Dockerfile`; the simulator setup in `sim/` builds on the lab's f1tenth_gym_ros image. The tests run without the simulator using `tests/fake_sim.py`, which is how CI runs them.

## Training and evaluation

Each suite in `tools/` trains whatever checkpoint is missing, evaluates it, and resumes where it stopped; with the committed `runs/` it only evaluates. Training a base policy takes about 30 minutes and an adaptation module about 1.5 hours on a 4-core CPU. A single evaluation cell (100 paired episodes at one grip level):

```bash
python experiments/e1_e2_calibration.py -n 100 --grips 0.4 \
    --phase1 runs/real_phase1_seed0/final.pt --phase2 runs/real_phase2_slipdr_seed0/final.pt \
    --config configs/real_phase2_probe.yaml --tire-model friction_circle --out /tmp/check
python tools/compare_runs.py /tmp/check results/retrain_nov2026/real/slipdr/seed0/nominal/e1_e2/run
```

Evaluation is deterministic, so with the versions in `constraints.txt` the second command reports all 300 episodes identical to the published run. With newer torch or numpy a few episodes can end differently (14 of 300 with torch 2.16 and numpy 2.5.5); the crash counts stay within one or two. Full instructions: [docs/REPRODUCE.md](docs/REPRODUCE.md) and [docs/RETRAINING.md](docs/RETRAINING.md). Figures: `python tools/make_figures.py` (writes `docs/figures/` from `results/` only).

## Trained models

All checkpoints the results cite are in `runs/` ([runs/README.md](runs/README.md) describes each one). For the car, use `runs/real_phase1_seedN/final.pt` (base policy) with `runs/real_phase2_slipdr_seedN/final.pt` (adaptation module), N = 0, 1 or 2. The ROS 2 node in `src/rma_deploy_pkg/` runs them at 100 Hz with the braking probe; see [docs/SIM_TO_REAL.md](docs/SIM_TO_REAL.md) and `deploy/`. To watch the node drive before using the car, run it in the simulator ([docs/SIMULATOR.md](docs/SIMULATOR.md)).

## Method

RMA ([Kumar et al., RSS 2021](https://arxiv.org/abs/2107.04034)) in two phases. In phase 1, a policy π(x, z) learns by DAgger from a grip-aware Pure Pursuit expert, with the true physics compressed into an 8-D vector z by an encoder. In phase 2, a 1-D CNN φ learns to predict z from the last 50 steps (0.5 s) of observations and actions; on the car, φ replaces the encoder. The policy sees 5 motion signals and 108 LiDAR ranges, with no map, pose or racing line. Simulation uses f1tenth_gym at 100 Hz with an added friction-circle tire model.

## Repository layout

```
results/retrain_nov2026/  raw results behind every reported number
runs/                     trained models (final.pt per run)
src/f1tenth_research/     environment, tire models, randomization, sensor model, probe,
                          DAgger and phase-2 training, metrics, evaluation harness
src/rma_deploy_pkg/       ROS 2 node for the car (100 Hz, probe, safety shield)
experiments/              evaluation scripts E0–E5
tools/                    experiment suites, figures, statistics, real-car test tools
configs/                  training and evaluation configs
docs/                     procedure, hand-off, results, pre-registration, sim-to-real notes,
                          test plans; result figures in docs/figures/
checkpoints/final/        July 2026 checkpoint used in the real-car pilot
analysis/, deploy/        real-car pilot analysis; scripts and install checklist for the car
sim/                      one-command simulator (f1tenth_gym_ros, as in the labs) with the controller
docker/, tests/           container definition; test suite run by CI
```

## Earlier work

Both are in this repository's history: the July 2026 pipeline at commit `9c3650d`, and the full record before the November reorganization at commit `0c2475a` (`git checkout <commit>` to look at either). The July poster figures (for example, 44% of the oracle gap closed) came from a pipeline with an untrained encoder and other bugs, described in [docs/BUGS_AND_LESSONS.md](docs/BUGS_AND_LESSONS.md); they should not be used. The repositories [`research_ws`](https://github.com/hawaii-nc/research_ws) and [`f1tenth-vader-deployment`](https://github.com/hawaii-nc/f1tenth-vader-deployment) are superseded by this one.

## Acknowledgments

Thanks to Prof. Modekurthy for advising the project, to Ederic Oytas for help with the lab and the VADER car, and to the UNLV Smart Cities REU (NSF Award #2349616).

## License

The code is MIT-licensed ([LICENSE](LICENSE)). The AUT, ESP, GBR and MCO maps are from [BDEvan5/f1tenth_benchmarks](https://github.com/BDEvan5/f1tenth_benchmarks) (Apache-2.0). The other tracks come from [f1tenth/f1tenth_racetracks](https://github.com/f1tenth/f1tenth_racetracks) (GPL-3.0) and are downloaded by `tools/prepare_tracks.py` rather than stored here.

"""
On-car launch. With no arguments it runs the November 2026 car models for seed 0 from
~/rma_deploy_ws/runs (the same files deploy/start_rma.sh uses), with the braking probe on,
100 Hz and the cautious start:

  ros2 launch rma_deploy_pkg veh_launch.py

  # another seed, or models kept somewhere else
  ros2 launch rma_deploy_pkg veh_launch.py checkpoint:=$RUNS/real_phase1_seed1/final.pt \
      adaptation:=$RUNS/real_phase2_slipdr_seed1/final.pt

  # non-adaptive baseline (nominal grip); keep the probe on so both controllers drive the same way
  ros2 launch rma_deploy_pkg veh_launch.py adaptation:=none

  # July 2026 pilot models (no probe, 50 Hz)
  ros2 launch rma_deploy_pkg veh_launch.py checkpoint:=$CKPT/phase1_v42.pt \
      adaptation:=$CKPT/phase2_crashtol_clean.pt probe:=0 control_freq:=50.0

probe_amplitude must match the phi checkpoint: -1.0 m/s (braking, the default) for the
runs/real_* models; +2.0 only for the ideal-sensor configuration Q, which is not for the car.
"""
import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


RUNS = os.path.expanduser('~/rma_deploy_ws/runs')


def generate_launch_description() -> LaunchDescription:
    args = [
        DeclareLaunchArgument('checkpoint', default_value=os.path.join(RUNS, 'real_phase1_seed0', 'final.pt')),
        DeclareLaunchArgument('adaptation', default_value=os.path.join(RUNS, 'real_phase2_slipdr_seed0', 'final.pt'),
                              description="'none' runs the base policy alone"),
        DeclareLaunchArgument('log_path', default_value='~/rma_data.csv'),
        DeclareLaunchArgument('odom_topic', default_value='/odom'),
        DeclareLaunchArgument('control_freq', default_value='100.0'),
        DeclareLaunchArgument('probe', default_value='1'),
        DeclareLaunchArgument('probe_amplitude', default_value='-1.0'),
        DeclareLaunchArgument('cautious_start', default_value='1'),
    ]

    rma_node = Node(
        package='rma_deploy_pkg',
        executable='rma_deployment_node',
        name='rma_deployment',
        output='screen',
        arguments=[
            '--actor_critic', LaunchConfiguration('checkpoint'),
            '--adaptation', LaunchConfiguration('adaptation'),
            '--log_path', LaunchConfiguration('log_path'),
            '--odom_topic', LaunchConfiguration('odom_topic'),
            '--control_freq', LaunchConfiguration('control_freq'),
            '--probe', LaunchConfiguration('probe'),
            '--probe_amplitude', LaunchConfiguration('probe_amplitude'),
            '--cautious_start', LaunchConfiguration('cautious_start'),
            '--scan_topic', '/scan',
            '--drive_topic', '/drive',
        ],
    )

    return LaunchDescription(args + [rma_node])

"""
Run the RMA controller in the F1TENTH simulator (f1tenth_gym_ros, the setup from
the unlv-f1 labs). Two ways, as in the lab assignments:

  # Simulator started separately, as in Labs 1-3: this launches only the controller.
  ros2 launch f1tenth_gym_ros gym_bridge_launch.py         # terminal 1
  ros2 launch rma_deploy_pkg sim_launch.py                 # terminal 2

  # One launch that also starts the simulator, on one of this repository's tracks
  # (maps/<track>.yaml, built by tools/prepare_tracks.py), with the car on the start line:
  ros2 launch rma_deploy_pkg sim_launch.py track:=esp_tight
  ros2 launch rma_deploy_pkg sim_launch.py track:=gbr_tight view:=car

./sim/start.sh does all of this from a fresh machine (see docs/SIMULATOR.md).

Arguments
  checkpoint, adaptation  default: the deployable November models,
                          runs/real_phase1_seed<seed>/final.pt and runs/real_phase2_slipdr_seed<seed>/final.pt;
                          adaptation:=none runs the base policy alone
  seed                    0, 1 or 2
  probe, probe_amplitude  braking probe; the runs/real_* models need probe:=1 and -1.0
  cautious_start          1 = low-grip belief until the first probe at speed (amendment 12)
  track                   empty = simulator already running; otherwise a map name in maps/
  view                    track (whole track from above) or car (follows the car); with track:= only
  log_path                per-step CSV, same columns as on the car

The simulator's physics is f1tenth_gym at the same commit the policies were trained
with, with its stock tire and nominal grip. Grip experiments use tools/ and experiments/.
"""
import copy
import math
import os
import tempfile
import time
from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo, OpaqueFunction
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node


def repo_root() -> Path:
    env = os.environ.get('RMA_REPO')
    if env:
        return Path(env)
    for parent in Path(os.path.realpath(__file__)).parents:   # symlink installs point back into the repo
        if (parent / 'runs').is_dir() and (parent / 'maps').is_dir():
            return parent
    return Path('/f1tenth-rma')


def start_pose(centerline_csv):
    """First centerline point, heading towards the next one (the raceline psi column is 90 degrees off)."""
    rows = [list(map(float, ln.split(',')[:2])) for ln in Path(centerline_csv).read_text().splitlines()
            if ln.strip() and not ln.startswith('#')]
    (x0, y0), (x1, y1) = rows[0], rows[1]
    return x0, y0, math.atan2(y1 - y0, x1 - x0), rows


def sim_config(track, maps):
    """f1tenth_gym_ros's sim.yaml with this track's map and start pose."""
    share = get_package_share_directory('f1tenth_gym_ros')
    cfg = yaml.safe_load(open(os.path.join(share, 'config', 'sim.yaml')))
    p = cfg['bridge']['ros__parameters']
    x, y, theta, centerline = start_pose(maps / f'{track}_centerline.csv')
    p.update(map_path=str(maps / track), map_img_ext='.png', sx=x, sy=y, stheta=theta, num_agent=1)
    return cfg, centerline


def rviz_config(view, centerline, window=(1728, 972), render=(1050, 860)):
    """
    gym_bridge.rviz with the camera on the whole track (top-down) or behind the car.
    window is the noVNC display (f1tenth_gym_ros/docker-compose.yml); render is the
    3D view inside it once RViz's side panels are drawn.
    """
    share = get_package_share_directory('f1tenth_gym_ros')
    rv = yaml.safe_load(open(os.path.join(share, 'launch', 'gym_bridge.rviz')))
    current = copy.deepcopy(rv['Visualization Manager']['Views']['Current'])
    if view == 'car':
        current.update({'Class': 'rviz_default_plugins/ThirdPersonFollower', 'Target Frame': 'ego_racecar/base_link',
                        'Distance': 3.5, 'Pitch': 0.55, 'Yaw': math.pi, 'Focal Point': {'X': 0, 'Y': 0, 'Z': 0},
                        'Value': 'ThirdPersonFollower (rviz_default_plugins)'})
    else:
        xs = [p[0] for p in centerline]
        ys = [p[1] for p in centerline]
        margin = 2.0
        w, h = max(xs) - min(xs) + 2 * margin, max(ys) - min(ys) + 2 * margin
        current = {'Class': 'rviz_default_plugins/TopDownOrtho', 'Name': 'Current View',
                   'Near Clip Distance': 0.01, 'Target Frame': '<Fixed Frame>', 'Value': 'TopDownOrtho (rviz_default_plugins)',
                   'X': (max(xs) + min(xs)) / 2, 'Y': (max(ys) + min(ys)) / 2, 'Angle': 0,
                   'Scale': 0.95 * min(render[0] / w, render[1] / h)}
        for display in rv['Visualization Manager']['Displays']:
            if display.get('Name') == 'Grid':     # a 10 m grid at the origin only clutters a whole-track view
                display['Enabled'] = False
    rv['Visualization Manager']['Views']['Current'] = current
    rv['Window Geometry'].update({'Width': window[0], 'Height': window[1], 'X': 0, 'Y': 0})
    return rv


def launch_setup(context, *args, **kwargs):
    def arg(name):
        return LaunchConfiguration(name).perform(context)

    repo = repo_root()
    seed = arg('seed')
    checkpoint = arg('checkpoint') or str(repo / 'runs' / f'real_phase1_seed{seed}' / 'final.pt')
    adaptation = arg('adaptation')
    if adaptation == 'none':
        adaptation = ''
    elif not adaptation:
        adaptation = str(repo / 'runs' / f'real_phase2_slipdr_seed{seed}' / 'final.pt')
    log_path = arg('log_path') or str(repo / 'sim_logs' / f'{time.strftime("%Y%m%d_%H%M%S")}_{arg("track") or "sim"}.csv')
    os.makedirs(os.path.dirname(os.path.expanduser(log_path)), exist_ok=True)

    pythonpath = os.pathsep.join(filter(None, [str(repo / 'src' / 'f1tenth_research'), os.environ.get('PYTHONPATH')]))
    actions = [Node(
        package='rma_deploy_pkg',
        executable='rma_deployment_node',
        name='rma_deployment',
        output='screen',
        arguments=[
            '--actor_critic', checkpoint,
            '--adaptation', adaptation,
            '--odom_topic', '/ego_racecar/odom',
            '--scan_topic', '/scan',
            '--drive_topic', '/drive',
            '--probe', arg('probe'),
            '--probe_amplitude', arg('probe_amplitude'),
            '--cautious_start', arg('cautious_start'),
            '--log_path', log_path,
        ],
        additional_env={'PYTHONPATH': pythonpath},
    ), LogInfo(msg=f'Controller: {checkpoint} + {adaptation or "no adaptation module"}; log: {log_path}')]

    track = arg('track')
    if not track:
        return actions

    # Same nodes as f1tenth_gym_ros/launch/gym_bridge_launch.py, with this track's config.
    maps = Path(os.environ.get('F1TENTH_MAPS_DIR', repo / 'maps'))
    if not (maps / f'{track}.yaml').exists():
        raise FileNotFoundError(f'{maps / track}.yaml not found; run tools/prepare_tracks.py first')
    cfg, centerline = sim_config(track, maps)
    out = Path(tempfile.gettempdir()) / 'rma_sim'
    out.mkdir(exist_ok=True)
    cfg_path = out / f'{track}_sim.yaml'
    cfg_path.write_text(yaml.safe_dump(cfg, sort_keys=False))
    for view in ('track', 'car'):     # both, so the other view can be opened with rviz2 -d
        (out / f'{track}_{view}.rviz').write_text(yaml.safe_dump(rviz_config(view, centerline), sort_keys=False))
    rviz_path = out / f'{track}_{arg("view")}.rviz'

    share = get_package_share_directory('f1tenth_gym_ros')
    actions += [
        Node(package='f1tenth_gym_ros', executable='gym_bridge', name='bridge', parameters=[str(cfg_path)]),
        Node(package='rviz2', executable='rviz2', name='rviz', arguments=['-d', str(rviz_path)]),
        Node(package='nav2_map_server', executable='map_server',
             parameters=[{'yaml_filename': str(maps / f'{track}.yaml')}, {'topic': 'map'}, {'frame_id': 'map'},
                         {'output': 'screen'}, {'use_sim_time': True}]),
        Node(package='nav2_lifecycle_manager', executable='lifecycle_manager', name='lifecycle_manager_localization',
             output='screen', parameters=[{'use_sim_time': True}, {'autostart': True}, {'node_names': ['map_server']}]),
        Node(package='robot_state_publisher', executable='robot_state_publisher', name='ego_robot_state_publisher',
             parameters=[{'robot_description': Command(['xacro ', os.path.join(share, 'launch', 'ego_racecar.xacro')])}],
             remappings=[('/robot_description', 'ego_robot_description')]),
        LogInfo(msg=f'Simulator on {track}. Open http://localhost:8080/vnc.html to watch.'),
    ]
    return actions


def generate_launch_description() -> LaunchDescription:
    return LaunchDescription([
        DeclareLaunchArgument('checkpoint', default_value=''),
        DeclareLaunchArgument('adaptation', default_value=''),
        DeclareLaunchArgument('seed', default_value='0'),
        DeclareLaunchArgument('probe', default_value='1'),
        DeclareLaunchArgument('probe_amplitude', default_value='-1.0'),
        DeclareLaunchArgument('cautious_start', default_value='1'),
        DeclareLaunchArgument('track', default_value=''),
        DeclareLaunchArgument('view', default_value='track'),
        DeclareLaunchArgument('log_path', default_value=''),
        OpaqueFunction(function=launch_setup),
    ])

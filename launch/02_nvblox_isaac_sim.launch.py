#!/usr/bin/env python3

"""
Modular nvblox Launch for Isaac Sim
Handles 3D reconstruction and mapping with RVIZ visualization.

Usage:
  ros2 launch vslam_nvblox_isaacsim 02_nvblox_isaac_sim.launch.py
  ros2 launch vslam_nvblox_isaacsim 02_nvblox_isaac_sim.launch.py num_cameras:=1
  ros2 launch vslam_nvblox_isaacsim 02_nvblox_isaac_sim.launch.py enable_rviz:=false
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.conditions import IfCondition
from launch_ros.actions import Node
import isaac_ros_launch_utils as lu

def generate_launch_description():
    """Launch nvblox for Isaac Sim with pose input from VSLAM."""
    
    # Launch arguments
    use_sim_time = LaunchConfiguration('use_sim_time')
    nvblox_mode = LaunchConfiguration('nvblox_mode')
    num_cameras = LaunchConfiguration('num_cameras')
    use_lidar = LaunchConfiguration('use_lidar')
    
    # Pose input settings
    use_pose_topic = LaunchConfiguration('use_pose_topic')
    pose_topic = LaunchConfiguration('pose_topic')
    
    # Visualization settings
    enable_rviz = LaunchConfiguration('enable_rviz')
    rviz_config_path = LaunchConfiguration('rviz_config_path')

    # Include the pose converter utility if needed
    pose_converter_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([
                FindPackageShare('vslam_nvblox_isaacsim'),
                'launch', 'utilities', 'vslam_pose_converter.launch.py'
            ])
        ]),
        launch_arguments={
            'input_odom_topic': '/visual_slam/tracking/odometry',
            'output_pose_topic': pose_topic,
        }.items(),
        condition=IfCondition(use_pose_topic)
    )
    
    # Include nvblox launch with Isaac Sim configuration
    nvblox_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([
                FindPackageShare('nvblox_examples_bringup'),
                'launch', 'perception', 'nvblox.launch.py'
            ])
        ]),
        launch_arguments={
            'camera': 'isaac_sim',
            'mode': nvblox_mode,
            'num_cameras': num_cameras,
            'lidar': use_lidar,
            'run_standalone': 'True',  # Create container within nvblox launch
        }.items()
    )
    
    # RVIZ node for visualization
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config_path],
        parameters=[{
            'use_sim_time': use_sim_time,
        }],
        condition=IfCondition(enable_rviz),
        output='screen'
    )

    return LaunchDescription([
        # Launch arguments
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation time'
        ),
        DeclareLaunchArgument(
            'nvblox_mode',
            default_value='static',
            choices=['static', 'dynamic', 'people_segmentation'],
            description='nvblox mapping mode'
        ),
        DeclareLaunchArgument(
            'num_cameras',
            default_value='1',
            choices=['1', '3'],
            description='Number of cameras for nvblox'
        ),
        DeclareLaunchArgument(
            'use_lidar',
            default_value='false',
            description='Enable lidar input for nvblox'
        ),
        DeclareLaunchArgument(
            'use_pose_topic',
            default_value='true',
            description='Use pose topic instead of TF for nvblox'
        ),
        DeclareLaunchArgument(
            'pose_topic',
            default_value='/pose',
            description='Pose topic for nvblox (converted from VSLAM odometry)'
        ),
        DeclareLaunchArgument(
            'enable_rviz',
            default_value='true',
            description='Launch RVIZ for visualization'
        ),
        DeclareLaunchArgument(
            'rviz_config_path',
            default_value=PathJoinSubstitution([
                FindPackageShare('nvblox_examples_bringup'), 'config', 'visualization', 'isaac_sim_example.rviz'
            ]),
            description='Path to RVIZ configuration file'
        ),
        
        # Launch components
        pose_converter_launch,
        nvblox_launch,
        rviz_node,
    ])
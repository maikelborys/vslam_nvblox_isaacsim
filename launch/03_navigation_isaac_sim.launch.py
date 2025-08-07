#!/usr/bin/env python3

"""
Modular Navigation Launch for Isaac Sim
Handles Nav2 navigation stack with nvblox integration.

Usage:
  ros2 launch vslam_nvblox_isaacsim 03_navigation_isaac_sim.launch.py
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    """Launch Navigation stack with nvblox costmap integration."""
    
    # Launch arguments
    use_sim_time = LaunchConfiguration('use_sim_time')
    nvblox_mode = LaunchConfiguration('nvblox_mode')
    
    # Topic remapping for Isaac Sim odometry
    # Remap Isaac Sim chassis/odom to standard /odom for navigation
    odom_remapper = Node(
        package='topic_tools',
        executable='relay',
        name='odom_relay',
        arguments=['/chassis/odom', '/odom'],
        parameters=[{
            'use_sim_time': use_sim_time,
        }],
        output='screen'
    )
    
    # Use direct Nav2 launch with custom nvblox parameters
    navigation_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([
                FindPackageShare('nav2_bringup'),
                'launch', 'navigation_launch.py'
            ])
        ]),
        launch_arguments={
            'params_file': PathJoinSubstitution([
                FindPackageShare('vslam_nvblox_isaacsim'), 
                'config', 'isaac_sim_nav2_params.yaml'
            ]),
            'container_name': 'nvblox_container',
            'use_composition': 'True',
            'use_sim_time': 'True',
        }.items()
    )
    
    # Static transform from map to odom (required for navigation)
    map_odom_transform = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='map_odom_transform',
        arguments=['0', '0', '0', '0', '0', '0', 'map', 'odom'],
        parameters=[{'use_sim_time': use_sim_time}],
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
            description='nvblox mapping mode for navigation'
        ),
        
        # Launch components
        odom_remapper,        # Fix Isaac Sim odometry topic mismatch
        map_odom_transform,   # Static map->odom transform
        navigation_launch,    # Navigation stack with nvblox
    ])
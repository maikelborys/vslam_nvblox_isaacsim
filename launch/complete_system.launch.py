#!/usr/bin/env python3

"""
Complete VSLAM + nvblox + Navigation System
Launches all components in the correct order with proper dependencies.

Usage:
  ros2 launch vslam_nvblox_isaacsim complete_system.launch.py
  ros2 launch vslam_nvblox_isaacsim complete_system.launch.py enable_navigation:=true
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.conditions import IfCondition

def generate_launch_description():
    """Launch complete VSLAM + nvblox + Navigation system."""
    
    # Launch arguments
    use_sim_time = LaunchConfiguration('use_sim_time')
    enable_imu_fusion = LaunchConfiguration('enable_imu_fusion')
    enable_navigation = LaunchConfiguration('enable_navigation')
    nvblox_mode = LaunchConfiguration('nvblox_mode')
    enable_rviz = LaunchConfiguration('enable_rviz')
    
    # 1. VSLAM Launch (starts immediately)
    vslam_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([
                FindPackageShare('vslam_nvblox_isaacsim'),
                'launch', '01_vslam_isaac_sim.launch.py'
            ])
        ]),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'enable_imu_fusion': enable_imu_fusion,
        }.items()
    )
    
    # 2. nvblox Launch (starts after VSLAM has time to initialize)
    nvblox_launch = TimerAction(
        period=5.0,  # Wait 5 seconds for VSLAM to start
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource([
                    PathJoinSubstitution([
                        FindPackageShare('vslam_nvblox_isaacsim'),
                        'launch', '02_nvblox_isaac_sim.launch.py'
                    ])
                ]),
                launch_arguments={
                    'use_sim_time': use_sim_time,
                    'nvblox_mode': nvblox_mode,
                    'enable_rviz': enable_rviz,
                }.items()
            )
        ]
    )
    
    # 3. Navigation Launch (starts after nvblox)
    navigation_launch = TimerAction(
        period=10.0,  # Wait 10 seconds for nvblox to build initial map
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource([
                    PathJoinSubstitution([
                        FindPackageShare('vslam_nvblox_isaacsim'),
                        'launch', '03_navigation_isaac_sim.launch.py'
                    ])
                ]),
                launch_arguments={
                    'use_sim_time': use_sim_time,
                    'nvblox_mode': nvblox_mode,
                }.items()
            )
        ],
        condition=IfCondition(enable_navigation)
    )

    return LaunchDescription([
        # Launch arguments
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
            description='Use simulation time'
        ),
        DeclareLaunchArgument(
            'enable_imu_fusion',
            default_value='false',
            description='Enable IMU fusion for VSLAM'
        ),
        DeclareLaunchArgument(
            'enable_navigation',
            default_value='true',
            description='Enable navigation stack'
        ),
        DeclareLaunchArgument(
            'nvblox_mode',
            default_value='static',
            choices=['static', 'dynamic', 'people_segmentation'],
            description='nvblox mapping mode'
        ),
        DeclareLaunchArgument(
            'enable_rviz',
            default_value='true',
            description='Launch RVIZ for visualization'
        ),
        
        # Launch sequence
        vslam_launch,      # Starts immediately
        nvblox_launch,     # Starts after 5s
        navigation_launch, # Starts after 10s (if enabled)
    ])
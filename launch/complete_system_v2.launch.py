#!/usr/bin/env python3

# SPDX-FileCopyrightText: NVIDIA CORPORATION & AFFILIATES
# Copyright (c) 2024 NVIDIA CORPORATION & AFFILIATES. All rights reserved.
# SPDX-License-Identifier: Apache-2.0

"""
Complete VSLAM + nvblox + Navigation system for Isaac Sim
Following official nvblox isaac_sim_example.launch.py architecture
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, TimerAction, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import SetParameter, Node, ComposableNodeContainer
from launch_ros.descriptions import ComposableNode

from nvblox_ros_python_utils.nvblox_launch_utils import NvbloxMode
from nvblox_ros_python_utils.nvblox_constants import NVBLOX_CONTAINER_NAME
import isaac_ros_launch_utils as lu


def generate_launch_description():
    """
    OFFICIAL NVBLOX ISAAC SIM WORKFLOW + VSLAM INTEGRATION
    
    Sequence (following official isaac_sim_example.launch.py):
    1. Set global parameters
    2. Launch VSLAM (our addition)
    3. Launch Navigation (before container) 
    4. Create nvblox container
    5. Launch nvblox perception
    6. Launch visualization
    """
    
    # Launch arguments
    use_sim_time = LaunchConfiguration('use_sim_time')
    nvblox_mode = LaunchConfiguration('nvblox_mode')
    num_cameras = LaunchConfiguration('num_cameras')
    enable_navigation = LaunchConfiguration('enable_navigation')
    enable_vslam = LaunchConfiguration('enable_vslam')
    enable_rviz = LaunchConfiguration('enable_rviz')
    log_level = LaunchConfiguration('log_level')
    
    # VSLAM camera topics (your namespace)
    vslam_left_image = LaunchConfiguration('vslam_left_image')
    vslam_left_camera_info = LaunchConfiguration('vslam_left_camera_info')
    vslam_right_image = LaunchConfiguration('vslam_right_image')
    vslam_right_camera_info = LaunchConfiguration('vslam_right_camera_info')
    vslam_imu_topic = LaunchConfiguration('vslam_imu_topic')

    # === 1. GLOBAL PARAMETERS (like official launch) ===
    set_sim_time = SetParameter('use_sim_time', use_sim_time)

    # === 2. VSLAM LAUNCH (our addition) ===
    vslam_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([
                FindPackageShare('vslam_nvblox_isaacsim'),
                'launch', '01_vslam_isaac_sim.launch.py'
            ])
        ]),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'left_image_topic': vslam_left_image,
            'left_camera_info_topic': vslam_left_camera_info,
            'right_image_topic': vslam_right_image,
            'right_camera_info_topic': vslam_right_camera_info,
            'imu_topic': vslam_imu_topic,
        }.items(),
        condition=IfCondition(enable_vslam)
    )

    # === 3. NAVIGATION LAUNCH (before container - official pattern) ===
    navigation_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([
                FindPackageShare('nvblox_examples_bringup'),
                'launch', 'navigation', 'nvblox_carter_navigation.launch.py'
            ])
        ]),
        launch_arguments={
            'container_name': NVBLOX_CONTAINER_NAME,
            'mode': nvblox_mode,
        }.items(),
        condition=IfCondition(enable_navigation)
    )

    # === 4. NVBLOX CONTAINER (official pattern - using isaac_ros_launch_utils) ===
    nvblox_container = lu.component_container(
        NVBLOX_CONTAINER_NAME, 
        container_type='isolated', 
        log_level=log_level
    )

    # === 5. VSLAM TO POSE CONVERTER (load into container) ===
    vslam_pose_converter = TimerAction(
        period=3.0,  # Wait for VSLAM to start
        actions=[
            Node(
                package='vslam_nvblox_isaacsim',
                executable='vslam_to_pose_converter.py',
                name='vslam_pose_converter',
                parameters=[{'use_sim_time': use_sim_time}],
                remappings=[
                    ('input_odometry', '/visual_slam/tracking/odometry'),
                    ('output_pose', '/pose')  # nvblox expects this
                ],
                output='screen'
            )
        ],
        condition=IfCondition(enable_vslam)
    )

    # === 6. NVBLOX PERCEPTION (official pattern) ===
    nvblox_perception_launch = TimerAction(
        period=5.0,  # Wait for container and VSLAM
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource([
                    PathJoinSubstitution([
                        FindPackageShare('nvblox_examples_bringup'),
                        'launch', 'perception', 'nvblox.launch.py'
                    ])
                ]),
                launch_arguments={
                    'container_name': NVBLOX_CONTAINER_NAME,
                    'mode': nvblox_mode,
                    'camera': 'isaac_sim',  # Use Isaac Sim camera config
                    'num_cameras': num_cameras,
                    'lidar': 'False',
                }.items()
            )
        ]
    )

    # === 7. VISUALIZATION (official pattern) ===
    visualization_launch = TimerAction(
        period=8.0,  # Wait for nvblox
        actions=[
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource([
                    PathJoinSubstitution([
                        FindPackageShare('nvblox_examples_bringup'),
                        'launch', 'visualization', 'visualization.launch.py'
                    ])
                ]),
                launch_arguments={
                    'mode': nvblox_mode,
                    'camera': 'isaac_sim',
                }.items()
            )
        ],
        condition=IfCondition(enable_rviz)
    )

    # === 8. ODOMETRY RELAY (Isaac Sim -> Nav2) ===
    odometry_relay = Node(
        package='topic_tools',
        executable='relay',
        name='odom_relay_isaac_sim',
        arguments=['/chassis/odom', '/odom'],  # Isaac Sim wheel odom -> Nav2
        parameters=[{'use_sim_time': use_sim_time}],
        output='screen',
        condition=IfCondition(enable_navigation)
    )

    # Build actions list (official pattern)
    actions = []
    
    # Launch arguments
    actions.extend([
        DeclareLaunchArgument('use_sim_time', default_value='True', description='Use simulation time'),
        DeclareLaunchArgument('nvblox_mode', default_value='static', choices=['static', 'dynamic'], description='nvblox reconstruction mode'),
        DeclareLaunchArgument('num_cameras', default_value='3', choices=['1', '3'], description='Number of cameras for reconstruction'),
        DeclareLaunchArgument('enable_navigation', default_value='true', description='Enable Nav2 navigation'),
        DeclareLaunchArgument('enable_vslam', default_value='true', description='Enable Visual SLAM'),
        DeclareLaunchArgument('enable_rviz', default_value='true', description='Enable RVIZ visualization'),
        DeclareLaunchArgument('log_level', default_value='info', choices=['debug', 'info', 'warn'], description='Logging level'),
        DeclareLaunchArgument('vslam_left_image', default_value='/front_stereo_camera_02/left/image_raw', description='VSLAM left camera image topic'),
        DeclareLaunchArgument('vslam_left_camera_info', default_value='/front_stereo_camera_02/left/camera_info', description='VSLAM left camera info topic'),
        DeclareLaunchArgument('vslam_right_image', default_value='/front_stereo_camera_02/right/image_raw', description='VSLAM right camera image topic'),
        DeclareLaunchArgument('vslam_right_camera_info', default_value='/front_stereo_camera_02/right/camera_info', description='VSLAM right camera info topic'),
        DeclareLaunchArgument('vslam_imu_topic', default_value='/front_stereo_imu/imu', description='VSLAM IMU topic'),
    ])

    # Launch sequence (following official isaac_sim_example.launch.py order)
    actions.extend([
        set_sim_time,           # 1. Global parameters
        vslam_launch,           # 2. VSLAM (our addition)  
        navigation_launch,      # 3. Navigation (before container)
        nvblox_container,       # 4. Container
        vslam_pose_converter,   # 5. Pose converter
        nvblox_perception_launch,  # 6. nvblox perception
        visualization_launch,   # 7. Visualization
        odometry_relay,         # 8. Odometry relay
    ])

    return LaunchDescription(actions)
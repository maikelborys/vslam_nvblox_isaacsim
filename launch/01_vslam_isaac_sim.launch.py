#!/usr/bin/env python3

"""
Modular VSLAM Launch for Isaac Sim
Handles Visual SLAM with customizable camera topics.

Usage:
  ros2 launch vslam_nvblox_isaacsim 01_vslam_isaac_sim.launch.py
  ros2 launch vslam_nvblox_isaacsim 01_vslam_isaac_sim.launch.py use_imu:=true
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import ComposableNodeContainer
from launch_ros.descriptions import ComposableNode

def generate_launch_description():
    """Launch Isaac Sim Visual SLAM module."""
    
    # Launch arguments
    use_sim_time = LaunchConfiguration('use_sim_time')
    enable_imu_fusion = LaunchConfiguration('enable_imu_fusion')
    enable_localization_n_mapping = LaunchConfiguration('enable_localization_n_mapping')
    
    # Camera topics - configurable for Isaac Sim or RealSense
    left_image_topic = LaunchConfiguration('left_image_topic')
    left_camera_info_topic = LaunchConfiguration('left_camera_info_topic')
    right_image_topic = LaunchConfiguration('right_image_topic')
    right_camera_info_topic = LaunchConfiguration('right_camera_info_topic')
    imu_topic = LaunchConfiguration('imu_topic')

    # Isaac ROS Visual SLAM Node
    visual_slam_node = ComposableNode(
        name='visual_slam_node',
        package='isaac_ros_visual_slam',
        plugin='nvidia::isaac_ros::visual_slam::VisualSlamNode',
        remappings=[
            ('visual_slam/image_0', left_image_topic),
            ('visual_slam/camera_info_0', left_camera_info_topic),
            ('visual_slam/image_1', right_image_topic),
            ('visual_slam/camera_info_1', right_camera_info_topic),
            ('visual_slam/imu', imu_topic)
        ],
        parameters=[{
            # Basic settings
            'use_sim_time': use_sim_time,
            'base_frame': 'base_link',
            'map_frame': 'map',
            'odom_frame': 'odom',
            'enable_slam_visualization': True,
            'enable_observations_view': True,
            'enable_landmarks_view': True,
            'enable_reading_slam_internals': True,
            'path_max_size': 1024,
            
            # Image settings 
            'rectified_images': False,
            'enable_image_denoising': True,
            'image_jitter_threshold_ms': 35.0,
            
            # IMU settings
            'enable_imu_fusion': enable_imu_fusion,
            'gyroscope_noise_density': 0.000244,
            'gyroscope_random_walk': 0.000019393,
            'accelerometer_noise_density': 0.001862,
            'accelerometer_random_walk': 0.003,
            'calibration_frequency': 200.0,
            
            # SLAM settings
            'enable_localization_n_mapping': enable_localization_n_mapping,
            'publish_map_to_odom_tf': True,
            'publish_odom_to_base_tf': True,
            'invert_map_to_odom_tf': False,
            'invert_odom_to_base_tf': False,
            
            # Performance settings
            'use_gpu': True,
            'gpu_id': 0,
            'num_cameras': 2,
            'stereo_camera_configuration': 0,  # Side-by-side stereo
            
            # Debug settings
            'enable_debug_mode': False,
            'debug_dump_path': '/tmp/',
        }]
    )

    # Visual SLAM container
    visual_slam_container = ComposableNodeContainer(
        name='vslam_container',
        namespace='',
        package='rclcpp_components',
        executable='component_container',
        composable_node_descriptions=[visual_slam_node],
        output='screen',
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
            description='Enable IMU fusion for Visual SLAM'
        ),
        DeclareLaunchArgument(
            'enable_localization_n_mapping',
            default_value='true',
            description='Enable localization and mapping (landmarks)'
        ),
        
        # Isaac Sim camera topics with corrected namespace
        DeclareLaunchArgument(
            'left_image_topic',
            default_value='/front_stereo_camera_02/left/image_raw',
            description='Left camera image topic'
        ),
        DeclareLaunchArgument(
            'left_camera_info_topic',
            default_value='/front_stereo_camera_02/left/camera_info',
            description='Left camera info topic'
        ),
        DeclareLaunchArgument(
            'right_image_topic',
            default_value='/front_stereo_camera_02/right/image_raw',
            description='Right camera image topic'
        ),
        DeclareLaunchArgument(
            'right_camera_info_topic',
            default_value='/front_stereo_camera_02/right/camera_info',
            description='Right camera info topic'
        ),
        DeclareLaunchArgument(
            'imu_topic',
            default_value='/front_stereo_imu/imu',
            description='IMU topic'
        ),
        
        # Launch container
        visual_slam_container,
    ])
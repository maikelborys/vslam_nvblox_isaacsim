#!/usr/bin/env python3

"""
VSLAM to Pose Converter Utility
Converts nav_msgs/Odometry to geometry_msgs/PoseStamped for nvblox.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

def generate_launch_description():
    """Launch VSLAM odometry to pose converter."""
    
    # Launch arguments
    input_odom_topic = LaunchConfiguration('input_odom_topic')
    output_pose_topic = LaunchConfiguration('output_pose_topic')
    
    # Pose converter node
    pose_converter_node = Node(
        package='vslam_nvblox_isaacsim',
        executable='vslam_to_pose_converter.py',
        name='vslam_pose_converter',
        remappings=[
            ('input_odometry', input_odom_topic),
            ('output_pose', output_pose_topic)
        ],
        parameters=[{
            'use_sim_time': True,
        }],
        output='screen'
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'input_odom_topic',
            default_value='/visual_slam/tracking/odometry',
            description='Input odometry topic from VSLAM'
        ),
        DeclareLaunchArgument(
            'output_pose_topic',
            default_value='/pose',
            description='Output pose topic for nvblox'
        ),
        
        pose_converter_node,
    ])
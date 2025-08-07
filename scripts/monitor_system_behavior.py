#!/usr/bin/env python3
"""
System Behavior Monitor for VSLAM + nvblox + Navigation Research

This script monitors key topics and TF behavior for research analysis.
Provides real-time data flow monitoring and performance metrics.

Usage:
    python3 monitor_system_behavior.py

Author: VSLAM nvblox Isaac Sim Integration Package
"""

import rclpy
from rclpy.node import Node
import time
from collections import defaultdict
import threading

# Message types
from nav_msgs.msg import Odometry, Path
from geometry_msgs.msg import PoseStamped, Twist
from sensor_msgs.msg import Image, PointCloud2
from nvblox_msgs.msg import DistanceMapSlice, Mesh
from isaac_ros_visual_slam_interfaces.msg import VisualSlamStatus


class SystemBehaviorMonitor(Node):
    """Monitor system behavior for research analysis."""
    
    def __init__(self):
        super().__init__('system_behavior_monitor')
        
        # Topic frequency tracking
        self.topic_counts = defaultdict(int)
        self.topic_last_time = defaultdict(float)
        self.topic_frequencies = defaultdict(float)
        
        # System metrics
        self.start_time = time.time()
        self.vslam_status = "Unknown"
        self.last_pose_time = 0.0
        self.navigation_active = False
        
        # Create subscribers for key topics
        self.create_subscriptions()
        
        # Start monitoring thread
        self.monitor_thread = threading.Thread(target=self.monitor_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        
        self.get_logger().info("🔬 System Behavior Monitor Started")
        self.get_logger().info("📊 Monitoring VSLAM + nvblox + Navigation data flow...")

    def create_subscriptions(self):
        """Create subscribers for all key topics."""
        
        # VSLAM topics
        self.create_subscription(Odometry, '/visual_slam/tracking/odometry', 
                               lambda msg: self.track_topic('/visual_slam/tracking/odometry'), 10)
        self.create_subscription(Path, '/visual_slam/tracking/slam_path',
                               lambda msg: self.track_topic('/visual_slam/tracking/slam_path'), 10)
        self.create_subscription(PointCloud2, '/visual_slam/vis/landmarks_cloud',
                               lambda msg: self.track_topic('/visual_slam/vis/landmarks_cloud'), 10)
        self.create_subscription(VisualSlamStatus, '/visual_slam/status',
                               self.vslam_status_callback, 10)
        
        # Pose converter
        self.create_subscription(PoseStamped, '/pose',
                               self.pose_callback, 10)
        
        # nvblox topics
        self.create_subscription(DistanceMapSlice, '/nvblox_node/static_map_slice',
                               lambda msg: self.track_topic('/nvblox_node/static_map_slice'), 10)
        self.create_subscription(PointCloud2, '/nvblox_node/static_esdf_pointcloud',
                               lambda msg: self.track_topic('/nvblox_node/static_esdf_pointcloud'), 10)
        self.create_subscription(Mesh, '/nvblox_node/mesh',
                               lambda msg: self.track_topic('/nvblox_node/mesh'), 10)
        
        # Navigation topics
        self.create_subscription(Twist, '/cmd_vel',
                               self.cmd_vel_callback, 10)
        self.create_subscription(Path, '/plan',
                               lambda msg: self.track_topic('/plan'), 10)
        self.create_subscription(Path, '/local_plan',
                               lambda msg: self.track_topic('/local_plan'), 10)
        
        # Isaac Sim topics
        self.create_subscription(Odometry, '/chassis/odom',
                               lambda msg: self.track_topic('/chassis/odom'), 10)
        self.create_subscription(Odometry, '/odom',
                               lambda msg: self.track_topic('/odom'), 10)
        
        # Camera topics (sample)
        self.create_subscription(Image, '/front_stereo_camera_02/left/image_raw',
                               lambda msg: self.track_topic('/front_stereo_camera_02/left/image_raw'), 10)

    def track_topic(self, topic_name):
        """Track topic frequency."""
        current_time = time.time()
        self.topic_counts[topic_name] += 1
        
        if self.topic_last_time[topic_name] > 0:
            dt = current_time - self.topic_last_time[topic_name]
            if dt > 0:
                # Moving average frequency calculation
                new_freq = 1.0 / dt
                if self.topic_frequencies[topic_name] == 0:
                    self.topic_frequencies[topic_name] = new_freq
                else:
                    # Simple moving average
                    alpha = 0.1
                    self.topic_frequencies[topic_name] = (
                        alpha * new_freq + (1 - alpha) * self.topic_frequencies[topic_name]
                    )
        
        self.topic_last_time[topic_name] = current_time

    def vslam_status_callback(self, msg):
        """Track VSLAM status."""
        self.vslam_status = msg.vo_state_string if hasattr(msg, 'vo_state_string') else "Active"

    def pose_callback(self, msg):
        """Track pose converter activity."""
        self.last_pose_time = time.time()
        self.track_topic('/pose')

    def cmd_vel_callback(self, msg):
        """Track navigation activity."""
        # Check if robot is actually moving
        linear = (msg.linear.x**2 + msg.linear.y**2 + msg.linear.z**2)**0.5
        angular = abs(msg.angular.z)
        self.navigation_active = (linear > 0.01 or angular > 0.01)
        self.track_topic('/cmd_vel')

    def monitor_loop(self):
        """Main monitoring loop."""
        while rclpy.ok():
            time.sleep(5.0)  # Update every 5 seconds
            self.print_system_status()

    def print_system_status(self):
        """Print comprehensive system status."""
        current_time = time.time()
        uptime = current_time - self.start_time
        
        print("\n" + "="*80)
        print(f"🔬 VSLAM + nvblox + Navigation System Monitor")
        print(f"⏰ Uptime: {uptime:.1f}s")
        print("="*80)
        
        # System health
        print("\n📊 SYSTEM HEALTH:")
        vslam_active = self.topic_frequencies.get('/visual_slam/tracking/odometry', 0) > 1.0
        nvblox_active = self.topic_frequencies.get('/nvblox_node/static_map_slice', 0) > 1.0
        pose_converter_active = (current_time - self.last_pose_time) < 1.0
        nav_publishing = self.topic_frequencies.get('/cmd_vel', 0) > 0.1
        
        print(f"  VSLAM:          {'🟢 ACTIVE' if vslam_active else '🔴 INACTIVE'} ({self.vslam_status})")
        print(f"  Pose Converter: {'🟢 ACTIVE' if pose_converter_active else '🔴 INACTIVE'}")
        print(f"  nvblox:         {'🟢 ACTIVE' if nvblox_active else '🔴 INACTIVE'}")
        print(f"  Navigation:     {'🟢 ACTIVE' if nav_publishing else '🔴 INACTIVE'} ({'Moving' if self.navigation_active else 'Stationary'})")
        
        # Topic frequencies
        print("\n📡 TOPIC FREQUENCIES (Hz):")
        important_topics = [
            '/visual_slam/tracking/odometry',
            '/pose', 
            '/nvblox_node/static_map_slice',
            '/cmd_vel',
            '/chassis/odom',
            '/odom',
            '/front_stereo_camera_02/left/image_raw'
        ]
        
        for topic in important_topics:
            freq = self.topic_frequencies.get(topic, 0)
            count = self.topic_counts.get(topic, 0)
            status_icon = "🟢" if freq > 0.5 else "🟡" if freq > 0.1 else "🔴"
            print(f"  {status_icon} {topic:<40} {freq:6.1f} Hz ({count} msgs)")
        
        # Data flow analysis
        print("\n🔄 DATA FLOW ANALYSIS:")
        camera_hz = self.topic_frequencies.get('/front_stereo_camera_02/left/image_raw', 0)
        vslam_hz = self.topic_frequencies.get('/visual_slam/tracking/odometry', 0)
        pose_hz = self.topic_frequencies.get('/pose', 0)
        nvblox_hz = self.topic_frequencies.get('/nvblox_node/static_map_slice', 0)
        nav_hz = self.topic_frequencies.get('/cmd_vel', 0)
        
        print(f"  Camera → VSLAM:     {camera_hz:.1f} Hz → {vslam_hz:.1f} Hz")
        print(f"  VSLAM → Pose:       {vslam_hz:.1f} Hz → {pose_hz:.1f} Hz")  
        print(f"  Pose → nvblox:      {pose_hz:.1f} Hz → {nvblox_hz:.1f} Hz")
        print(f"  nvblox → Nav:       {nvblox_hz:.1f} Hz → {nav_hz:.1f} Hz")
        
        # Performance warnings
        print("\n⚠️  PERFORMANCE WARNINGS:")
        warnings = []
        if vslam_hz < 15.0 and vslam_hz > 0:
            warnings.append(f"VSLAM frequency low: {vslam_hz:.1f} Hz (expected ~20 Hz)")
        if pose_hz < vslam_hz * 0.8 and vslam_hz > 0:
            warnings.append(f"Pose converter dropping messages: {pose_hz:.1f}/{vslam_hz:.1f} Hz")
        if nvblox_hz < 8.0 and nvblox_hz > 0:
            warnings.append(f"nvblox costmap low: {nvblox_hz:.1f} Hz (expected ~10 Hz)")
        if camera_hz > 0 and vslam_hz == 0:
            warnings.append("Camera data available but VSLAM not processing")
        if pose_hz > 0 and nvblox_hz == 0:
            warnings.append("Pose data available but nvblox not processing")
            
        if not warnings:
            print("  🟢 No performance issues detected")
        else:
            for warning in warnings:
                print(f"  🟡 {warning}")


def main(args=None):
    """Main function."""
    rclpy.init(args=args)
    
    try:
        monitor = SystemBehaviorMonitor()
        rclpy.spin(monitor)
    except KeyboardInterrupt:
        print("\n🛑 System Behavior Monitor Stopped")
    finally:
        rclpy.shutdown()


if __name__ == '__main__':
    main()
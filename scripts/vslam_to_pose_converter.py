#!/usr/bin/env python3

"""
VSLAM to Pose Converter Script
Converts VSLAM odometry messages to pose messages for nvblox.
"""

import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from geometry_msgs.msg import PoseStamped

class VSLAMToPoseConverter(Node):
    def __init__(self):
        super().__init__('vslam_to_pose_converter')
        
        # Subscriber to VSLAM odometry
        self.subscription = self.create_subscription(
            Odometry,
            'input_odometry',
            self.odometry_callback,
            10
        )
        
        # Publisher for pose
        self.publisher = self.create_publisher(
            PoseStamped,
            'output_pose',
            10
        )
        
        self.get_logger().info('VSLAM to Pose Converter started')
        self.get_logger().info('Converting /visual_slam/tracking/odometry → /pose')

    def odometry_callback(self, msg: Odometry):
        """Convert Odometry to PoseStamped for nvblox"""
        try:
            pose_msg = PoseStamped()
            
            # Copy header
            pose_msg.header = msg.header
            
            # Copy pose (position and orientation)
            pose_msg.pose = msg.pose.pose
            
            # Publish converted pose
            self.publisher.publish(pose_msg)
            
        except Exception as e:
            self.get_logger().error(f'Pose conversion error: {str(e)}')

def main(args=None):
    rclpy.init(args=args)
    node = VSLAMToPoseConverter()
    
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
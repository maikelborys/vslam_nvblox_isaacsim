# Isaac Sim + VSLAM Configuration Guide

## Overview

This guide explains how to configure Isaac Sim to work with VSLAM-driven odometry instead of Isaac Sim's built-in odometry.

## Problem

By default, Isaac Sim publishes the `odom → base_link` transform, which conflicts with VSLAM's odometry output.

## Solution

Configure Isaac Sim to **NOT publish odometry TF**, allowing VSLAM to provide the `odom → base_link` transform.

## Isaac Sim Configuration Methods

### Method 1: Disable TF Publishing in USD Scene

In your Isaac Sim USD scene or Python script:

```python
# Option A: Disable DifferentialBase TF publishing
from omni.isaac.dynamic_control import _dynamic_control

# Get the differential base
differential_base = _dynamic_control.acquire_differential_base_interface()

# Disable TF publishing for the robot base
# This prevents Isaac Sim from publishing odom->base_link
robot_prim_path = "/Nova_Carter_ROS"  # Your robot path
differential_base.set_enable_ground_truth_reporting(robot_prim_path, False)
```

### Method 2: Configure via ROS Bridge Settings

In Isaac Sim ROS Bridge configuration:

```python
# Disable odometry publishing in ros_bridge
from omni.isaac.ros_bridge import OdometryBridge

# Create odometry bridge but disable TF publishing
odom_bridge = OdometryBridge(
    prim_path="/Nova_Carter_ROS/chassis_link",
    topic_name="/chassis/odom",
    publish_odom_tf=False  # KEY: Disable TF publishing
)
```

### Method 3: ROS Launch Override (Backup)

If you can't modify Isaac Sim, override in ROS launch:

```python
# TF filter node to remove conflicting transforms
tf_filter_node = Node(
    package='tf2_ros',
    executable='tf2_echo',  # or custom filter node
    name='tf_filter',
    # Custom logic to filter out odom->base_link from Isaac Sim
)
```

## TF Chain Configuration

### Target TF Structure

```
map → odom → base_link → camera_frames
      ↑
   VSLAM provides this transform
   
static transforms:
base_link → front_stereo_camera_left_optical
base_link → front_stereo_camera_right_optical
```

### VSLAM Frame Configuration

Ensure VSLAM publishes transforms in the correct frame hierarchy:

```yaml
# VSLAM configuration
vslam_params:
  map_frame: "map"
  odom_frame: "odom" 
  base_frame: "base_link"
  camera_optical_frame: "front_stereo_camera_left_optical"
```

## Data Flow

### With Isaac Sim Odometry (Default):
```
Isaac Sim → /tf (odom→base_link)
Isaac Sim → /chassis/odom (wheel odometry)
Isaac Sim → camera topics
nvblox → subscribes to /tf for pose
```

### With VSLAM Odometry (Our Setup):
```
VSLAM → /tf (odom→base_link) 
VSLAM → /visual_slam/tracking/odometry
Isaac Sim → /chassis/odom (wheel odometry)
Isaac Sim → camera topics
Converter → /visual_slam/tracking/odometry → /pose
nvblox → subscribes to /pose
```

## Verification Commands

Check TF publishers:
```bash
# Check who's publishing odom->base_link
ros2 run tf2_ros tf2_echo odom base_link

# List TF publishers
ros2 topic info /tf

# Check VSLAM odometry
ros2 topic echo /visual_slam/tracking/odometry --once
```

## Troubleshooting

### Multiple TF Publishers Warning
If you see warnings about duplicate transforms:
- Verify Isaac Sim TF publishing is disabled
- Check for multiple navigation launches

### VSLAM Not Providing TF
- Check camera topics are being published
- Verify camera_info has correct distortion model
- Check VSLAM initialization status

### nvblox No Pose Data
- Verify /pose topic is being published by converter
- Check nvblox is subscribed to /pose topic
- Verify TF tree is complete

## Benefits of This Approach

1. **Modular**: VSLAM, nvblox, navigation can run independently
2. **Realistic**: Matches real robot setup (no perfect ground truth)
3. **Adaptable**: Easy transition to RealSense D455
4. **Robust**: VSLAM provides visual-inertial odometry
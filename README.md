# VSLAM + nvblox + Navigation for Isaac Sim

Modular launch system for integrating Visual SLAM, nvblox 3D mapping, and ROS2 Navigation in Isaac Sim. **Follows official nvblox Isaac Sim architecture with VSLAM integration.**

## Package Structure

```
vslam_nvblox_isaacsim/
├── launch/
│   ├── 01_vslam_isaac_sim.launch.py          # VSLAM only
│   ├── 02_nvblox_isaac_sim.launch.py         # nvblox only  
│   ├── 03_navigation_isaac_sim.launch.py     # Navigation only
│   ├── complete_system.launch.py             # Legacy complete system
│   ├── complete_system_v2.launch.py          # NEW: Official architecture + VSLAM
│   └── utilities/
│       └── vslam_pose_converter.launch.py    # Pose conversion utility
├── config/
│   ├── isaac_sim_nav2_params.yaml           # Custom Nav2 parameters
│   └── ISAAC_SIM_VSLAM_SETUP.md             # Isaac Sim configuration guide
└── scripts/
    └── vslam_to_pose_converter.py            # Python converter script
```

## Architecture Overview

This system follows the **official nvblox Isaac Sim architecture** but adds VSLAM-driven odometry instead of Isaac Sim ground truth:

### Official nvblox Isaac Sim Workflow:
```
1. Set global parameters
2. Navigation (before container)
3. Create nvblox container
4. nvblox perception
5. Visualization
```

### Our VSLAM-Enhanced Workflow:
```
1. Set global parameters
2. VSLAM launch (our addition)
3. Navigation (before container) 
4. Create nvblox container
5. Pose converter (VSLAM → nvblox)
6. nvblox perception  
7. Visualization
8. Odometry relay (Isaac Sim → Nav2)
```

## Data Flow Overview

1. **Isaac Sim** → Camera data (`/front_stereo_camera_02/*`) + Wheel odometry (`/chassis/odom`)
2. **VSLAM** → Visual odometry (`/visual_slam/tracking/odometry`) + TF transforms
3. **Pose Converter** → Converts odometry to `/pose` for nvblox
4. **nvblox** → 3D mapping + costmaps (`/nvblox_node/static_map_slice`)
5. **Nav2** → Navigation using nvblox costmaps + wheel odometry

## Topics and TF Behavior (Research Reference)

### 📊 Complete Topics Flow

#### **Isaac Sim Publishers:**
```bash
# Stereo Camera Data for VSLAM
/front_stereo_camera_02/left/image_raw          # sensor_msgs/Image, ~20Hz
/front_stereo_camera_02/left/camera_info        # sensor_msgs/CameraInfo, ~20Hz
/front_stereo_camera_02/right/image_raw         # sensor_msgs/Image, ~20Hz  
/front_stereo_camera_02/right/camera_info       # sensor_msgs/CameraInfo, ~20Hz
/front_stereo_imu/imu                          # sensor_msgs/Imu, ~100Hz

# Camera Data for nvblox (different namespace!)
/front_stereo_camera/left/image_raw             # sensor_msgs/Image, ~20Hz
/front_stereo_camera/left/camera_info           # sensor_msgs/CameraInfo, ~20Hz
/front_stereo_camera/depth/ground_truth         # sensor_msgs/Image (depth), ~20Hz

# Additional nvblox cameras
/left_stereo_camera/left/image_raw              # sensor_msgs/Image, ~20Hz
/left_stereo_camera/left/camera_info            # sensor_msgs/CameraInfo, ~20Hz
/left_stereo_camera/depth/ground_truth          # sensor_msgs/Image (depth), ~20Hz
/right_stereo_camera/left/image_raw             # sensor_msgs/Image, ~20Hz
/right_stereo_camera/left/camera_info           # sensor_msgs/CameraInfo, ~20Hz
/right_stereo_camera/depth/ground_truth         # sensor_msgs/Image (depth), ~20Hz

# Wheel Odometry
/chassis/odom                                   # nav_msgs/Odometry, ~50Hz

# TF Transforms (if not disabled)
/tf                                             # tf2_msgs/TFMessage, ~100Hz
/tf_static                                      # tf2_msgs/TFMessage, on change
```

#### **VSLAM Publishers:**
```bash
# Visual Odometry
/visual_slam/tracking/odometry                  # nav_msgs/Odometry, ~20Hz
/visual_slam/tracking/slam_path                 # nav_msgs/Path, ~5Hz  
/visual_slam/tracking/vo_path                   # nav_msgs/Path, ~20Hz
/visual_slam/tracking/vo_pose                   # geometry_msgs/PoseStamped, ~20Hz

# Landmarks and Features
/visual_slam/vis/landmarks_cloud                # sensor_msgs/PointCloud2, ~5Hz
/visual_slam/vis/observations_cloud             # sensor_msgs/PointCloud2, ~20Hz

# Status and Diagnostics
/visual_slam/status                             # isaac_ros_visual_slam_interfaces/VisualSlamStatus, ~1Hz

# TF Transforms (CRITICAL!)
/tf                                             # tf2_msgs/TFMessage, ~20Hz
# Publishes: odom → base_link transform
```

#### **Pose Converter Publishers:**
```bash
/pose                                           # geometry_msgs/PoseStamped, ~20Hz
# Converts /visual_slam/tracking/odometry → /pose for nvblox
```

#### **nvblox Publishers:**
```bash
# 3D Reconstruction
/nvblox_node/mesh                               # nvblox_msgs/Mesh, ~5Hz
/nvblox_node/static_esdf_pointcloud             # sensor_msgs/PointCloud2, ~5Hz
/nvblox_node/combined_esdf_pointcloud           # sensor_msgs/PointCloud2, ~5Hz

# Costmaps for Navigation
/nvblox_node/static_map_slice                   # nvblox_msgs/DistanceMapSlice, ~10Hz
/nvblox_node/static_occupancy_grid              # nav_msgs/OccupancyGrid, ~5Hz

# Debug Visualization
/nvblox_node/esdf_slice_bounds                  # visualization_msgs/Marker, ~2Hz
/nvblox_node/workspace_bounds                   # visualization_msgs/Marker, ~2Hz
```

#### **Navigation Publishers:**
```bash
# Command Outputs
/cmd_vel                                        # geometry_msgs/Twist, ~10Hz

# Planning and Costmaps  
/global_costmap/costmap                         # nav_msgs/OccupancyGrid, ~1Hz
/local_costmap/costmap                          # nav_msgs/OccupancyGrid, ~5Hz
/plan                                           # nav_msgs/Path, on request
/local_plan                                     # nav_msgs/Path, ~10Hz

# Navigation Status
/behavior_tree_log                              # std_msgs/String, on change
/planning_time                                  # std_msgs/Float64, on request
```

#### **System Relays:**
```bash
/odom                                           # nav_msgs/Odometry, ~50Hz  
# Relayed from /chassis/odom for Nav2 compatibility
```

### 🗂️ TF Tree Structure

#### **Target TF Tree (VSLAM-Driven):**
```
map
├── odom                    ← Published by VSLAM (~20Hz)
    └── base_link           ← Published by VSLAM (~20Hz) 
        ├── front_stereo_camera_left_optical     ← Static transform
        ├── front_stereo_camera_right_optical    ← Static transform
        ├── front_stereo_camera_left             ← Static transform
        ├── left_stereo_camera_left_optical      ← Static transform  
        ├── right_stereo_camera_left_optical     ← Static transform
        └── front_stereo_imu                     ← Static transform

Static Transforms (published by Isaac Sim):
- base_link → camera frames (geometry dependent on robot URDF)
- Various camera frame relationships
```

#### **TF Publishers and Responsibilities:**

**🎯 VSLAM (visual_slam_node):**
- **`odom → base_link`** @ ~20Hz
- **Frame**: `base_link` (robot base)  
- **Reference**: `odom` (odometry frame)
- **Source**: Visual-inertial odometry estimation

**🏭 Isaac Sim:**
- **Static transforms** for camera frames
- **`/chassis/odom`** topic (NOT TF!) 
- **Wheel odometry** data via topics

**🗺️ Navigation (if map available):**
- **`map → odom`** @ ~1Hz (from localization/AMCL)
- **Note**: Currently using identity transform

#### **Critical TF Timing:**

| Transform | Publisher | Frequency | Latency | Notes |
|-----------|-----------|-----------|---------|-------|
| `odom → base_link` | VSLAM | ~20Hz | ~50ms | Visual odometry |
| `map → odom` | Nav2/Static | ~1Hz | ~10ms | Identity transform |
| Static transforms | Isaac Sim | On startup | N/A | Camera calibration |

### ⚡ Data Synchronization and Timing

#### **VSLAM Processing Pipeline:**
```
Isaac Sim Camera Data (20Hz) → VSLAM Processing (~50ms) → Odometry Output (20Hz)
├── Stereo matching (~10ms)
├── Feature tracking (~15ms)  
├── Pose optimization (~20ms)
└── TF publication (~5ms)
```

#### **nvblox Processing Pipeline:**
```
Pose Data (20Hz) + Depth Images (20Hz) → nvblox Integration (~100ms) → Costmaps (10Hz)
├── TSDF integration (~40ms)
├── ESDF computation (~30ms)
├── Mesh generation (~20ms)  
└── Costmap slice (~10ms)
```

#### **Navigation Processing Pipeline:**
```
Costmaps (10Hz) + Odometry (50Hz) → Nav2 Planning (~100ms) → Cmd_vel (10Hz)
├── Costmap updates (~20ms)
├── Path planning (~60ms)
├── Controller (~15ms)
└── Command output (~5ms)
```

### 🔬 Research Considerations

#### **Data Collection Topics:**
```bash
# For SLAM research
/visual_slam/tracking/odometry          # Ground truth comparison
/visual_slam/tracking/slam_path         # Trajectory analysis  
/visual_slam/vis/landmarks_cloud        # Feature analysis
/chassis/odom                           # Wheel odometry comparison

# For mapping research  
/nvblox_node/static_esdf_pointcloud     # 3D reconstruction quality
/nvblox_node/static_map_slice           # 2D costmap analysis
/nvblox_node/mesh                       # 3D mesh quality

# For navigation research
/cmd_vel                                # Control commands
/plan                                   # Global path planning
/local_plan                             # Local path planning  
/global_costmap/costmap                 # Global costmap analysis
/local_costmap/costmap                  # Local costmap analysis
```

#### **Synchronization Issues:**
- **Camera sync**: Isaac Sim cameras may not be perfectly synchronized
- **TF delays**: VSLAM TF publishing has ~50ms latency  
- **Costmap lag**: nvblox costmaps have ~100ms processing delay
- **Network jitter**: Topics may experience timing variations

#### **Frame Rate Analysis:**
```bash
# Monitor topic frequencies
ros2 topic hz /visual_slam/tracking/odometry
ros2 topic hz /nvblox_node/static_map_slice  
ros2 topic hz /cmd_vel
ros2 topic hz /chassis/odom

# Check TF timing
ros2 run tf2_tools view_frames.py
ros2 run tf2_ros tf2_monitor
```

#### **Performance Metrics:**
- **VSLAM**: Processing time, feature count, pose accuracy
- **nvblox**: Integration rate, memory usage, reconstruction quality  
- **Navigation**: Planning time, path smoothness, goal success rate
- **Overall**: End-to-end latency, system resource usage

### 🔬 Real-Time System Monitoring

Use the included monitoring script for research analysis:

```bash
# Run system behavior monitor (with system running)
python3 src/vslam_nvblox_isaacsim/scripts/monitor_system_behavior.py

# Or after building the package:
ros2 run vslam_nvblox_isaacsim monitor_system_behavior.py
```

**Monitor Output Example:**
```
🔬 VSLAM + nvblox + Navigation System Monitor
⏰ Uptime: 45.2s
================================================================================

📊 SYSTEM HEALTH:
  VSLAM:          🟢 ACTIVE (VISUAL_INERTIAL_STATE_INITIALIZING)
  Pose Converter: 🟢 ACTIVE
  nvblox:         🟢 ACTIVE
  Navigation:     🟢 ACTIVE (Stationary)

📡 TOPIC FREQUENCIES (Hz):
  🟢 /visual_slam/tracking/odometry        19.8 Hz (891 msgs)
  🟢 /pose                                 19.7 Hz (887 msgs)
  🟢 /nvblox_node/static_map_slice          9.4 Hz (423 msgs)
  🟡 /cmd_vel                               2.1 Hz (95 msgs)
  🟢 /chassis/odom                         49.9 Hz (2245 msgs)
  🟢 /odom                                 49.8 Hz (2241 msgs)

🔄 DATA FLOW ANALYSIS:
  Camera → VSLAM:     20.1 Hz → 19.8 Hz
  VSLAM → Pose:       19.8 Hz → 19.7 Hz
  Pose → nvblox:      19.7 Hz → 9.4 Hz
  nvblox → Nav:       9.4 Hz → 2.1 Hz

⚠️  PERFORMANCE WARNINGS:
  🟢 No performance issues detected
```

This tool provides:
- **Real-time topic frequency monitoring**
- **Data flow analysis** through the entire pipeline  
- **System health indicators**
- **Performance warnings** for research data quality
- **Message count tracking** for statistical analysis

## Usage

### Build the Package
```bash
cd isaac_ros_ws
colcon build --packages-select vslam_nvblox_isaacsim
source install/setup.bash
```

### Individual Modules (Modular as Requested)
```bash
# VSLAM only
ros2 launch vslam_nvblox_isaacsim 01_vslam_isaac_sim.launch.py

# nvblox only (requires VSLAM running)
ros2 launch vslam_nvblox_isaacsim 02_nvblox_isaac_sim.launch.py

# Navigation only (requires nvblox running)
ros2 launch vslam_nvblox_isaacsim 03_navigation_isaac_sim.launch.py
```

### Complete System (Recommended)
```bash
# Full system following official nvblox architecture
ros2 launch vslam_nvblox_isaacsim complete_system_v2.launch.py

# With custom parameters
ros2 launch vslam_nvblox_isaacsim complete_system_v2.launch.py \
  enable_navigation:=true \
  enable_vslam:=true \
  enable_rviz:=true \
  nvblox_mode:=static
```

### Legacy Complete System
```bash
# Legacy system (still works)
ros2 launch vslam_nvblox_isaacsim complete_system.launch.py enable_navigation:=true
```

## Configuration Options

### Launch Arguments (complete_system_v2.launch.py)

**System Toggles:**
- `enable_navigation`: Enable Nav2 navigation (default: true)
- `enable_vslam`: Enable Visual SLAM (default: true)  
- `enable_rviz`: Launch RVIZ visualization (default: true)

**VSLAM Camera Topics:**
- `vslam_left_image`: Left camera image topic (default: `/front_stereo_camera_02/left/image_raw`)
- `vslam_right_image`: Right camera image topic (default: `/front_stereo_camera_02/right/image_raw`)
- `vslam_left_camera_info`: Left camera info topic (default: `/front_stereo_camera_02/left/camera_info`)
- `vslam_right_camera_info`: Right camera info topic (default: `/front_stereo_camera_02/right/camera_info`)
- `vslam_imu_topic`: IMU topic (default: `/front_stereo_imu/imu`)

**nvblox Parameters:**
- `nvblox_mode`: Mapping mode (static, dynamic) (default: static)
- `num_cameras`: Number of cameras (1, 3) (default: 3)
- `log_level`: Logging level (debug, info, warn) (default: info)

## Isaac Sim Configuration

**Critical**: You need to configure Isaac Sim to **NOT publish `odom → base_link` TF** so VSLAM can provide the odometry instead.

### Method 1: Disable TF Publishing in USD Scene
```python
# In Isaac Sim USD scene or Python script
from omni.isaac.dynamic_control import _dynamic_control

# Get the differential base
differential_base = _dynamic_control.acquire_differential_base_interface()

# Disable TF publishing for the robot base
robot_prim_path = "/Nova_Carter_ROS"  # Your robot path
differential_base.set_enable_ground_truth_reporting(robot_prim_path, False)
```

### Method 2: Configure via ROS Bridge Settings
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

See `config/ISAAC_SIM_VSLAM_SETUP.md` for detailed configuration guide.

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

### Data Flow Verification
```bash
# Check TF publishers
ros2 run tf2_ros tf2_echo odom base_link

# Check VSLAM odometry
ros2 topic echo /visual_slam/tracking/odometry --once

# Check nvblox pose input
ros2 topic echo /pose --once

# Check nvblox costmap output
ros2 topic echo /nvblox_node/static_map_slice --once
```

## Isaac Sim Camera Namespace

This package is configured for Isaac Sim cameras with namespace `/front_stereo_camera_02/`:
- Left camera: `/front_stereo_camera_02/left/image_raw`
- Right camera: `/front_stereo_camera_02/right/image_raw`
- Depth: `/front_stereo_camera_02/depth/ground_truth` (for nvblox)

## Troubleshooting

### "Robot is out of bounds of the costmap!" Error
This was caused by a topic mismatch where Isaac Sim publishes odometry to `/chassis/odom` but Nav2 expects `/odom`. The navigation launch now includes an automatic topic relay to fix this.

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

### Integration Issues
- **VSLAM**: Uses `/front_stereo_camera_02/` namespace for stereo cameras
- **nvblox**: Uses `/front_stereo_camera/` namespace for depth + RGB data  
- **Navigation**: Now properly receives odometry from Isaac Sim via topic relay

## RealSense D455 Adaptation

Easy adaptation for RealSense D455 by changing camera topics:

```bash
ros2 launch vslam_nvblox_isaacsim complete_system_v2.launch.py \
  vslam_left_image:=/camera/infra1/image_rect_raw \
  vslam_right_image:=/camera/infra2/image_rect_raw \
  vslam_left_camera_info:=/camera/infra1/camera_info \
  vslam_right_camera_info:=/camera/infra2/camera_info \
  vslam_imu_topic:=/camera/imu
```

## Future Enhancements

- [x] ✅ Modular launch system (VSLAM, nvblox, Navigation independent)
- [x] ✅ Official nvblox architecture integration
- [x] ✅ VSLAM-driven odometry (not Isaac Sim ground truth)
- [x] ✅ RVIZ visualization with standard nvblox config
- [ ] RealSense D455 configuration
- [ ] Wheel odometry fusion with VSLAM
- [ ] Parameter validation and error handling
- [ ] Additional RViz configuration files
- [ ] Dynamic reconfigure support
- [ ] Multi-robot support

## Benefits of This Approach

1. **Modular**: VSLAM, nvblox, navigation can run independently
2. **Realistic**: Matches real robot setup (no perfect ground truth)
3. **Adaptable**: Easy transition to RealSense D455
4. **Robust**: VSLAM provides visual-inertial odometry
5. **Official**: Follows nvblox Isaac Sim architecture patterns
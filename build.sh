#!/bin/bash

# Build script for warehouse simulation

echo "========================================="
echo "Building ROS2 Warehouse Simulation"
echo "========================================="

# Navigate to workspace root (script location)
cd "$(dirname "$0")"

# Check if in workspace
if [ ! -d "src/warehouse_bot" ]; then
    echo "Error: Not in workspace root directory"
    echo "Current directory: $(pwd)"
    echo "Expected to find: src/warehouse_bot"
    exit 1
fi

# Clean previous build (optional)
if [ "$1" == "clean" ]; then
    echo "Cleaning previous build..."
    rm -rf build install log
fi

# Install dependencies
echo "Installing dependencies..."
rosdep install --from-paths src --ignore-src -r -y

# Build the package
echo "Building package..."
colcon build --packages-select warehouse_bot --symlink-install

# Check if build succeeded
if [ $? -eq 0 ]; then
    echo ""
    echo "========================================="
    echo "Build successful!"
    echo "========================================="
    echo ""
    echo "To run the simulation:"
    echo "  source install/setup.bash"
    echo "  ros2 launch warehouse_bot warehouse_sim.launch.py"
    echo ""
else
    echo ""
    echo "========================================="
    echo "Build failed!"
    echo "========================================="
    exit 1
fi

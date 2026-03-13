cmake_minimum_required(VERSION 3.8)
project(warehouse_bot)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# Find dependencies
find_package(ament_cmake REQUIRED)
find_package(rclpy REQUIRED)
find_package(std_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(visualization_msgs REQUIRED)
find_package(rosidl_default_generators REQUIRED)

# Generate custom interfaces
rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/RobotStatus.msg"
  "msg/Package.msg"
  "srv/AssignTask.srv"
  "srv/GetAvailableRobots.srv"
  "action/DeliverPackage.action"
  DEPENDENCIES std_msgs geometry_msgs
)

# Install Python scripts
install(PROGRAMS
  scripts/warehouse_manager.py
  scripts/robot_controller.py
  scripts/task_client.py
  scripts/monitor.py
  DESTINATION lib/${PROJECT_NAME}
)

# Install launch files
install(DIRECTORY
  launch
  config
  rviz
  DESTINATION share/${PROJECT_NAME}
)

ament_package()

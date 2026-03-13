from launch import LaunchDescription
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.substitutions import FindPackageShare
from launch import conditions
import os


def generate_launch_description():
    # Get package share directory
    pkg_share = FindPackageShare('warehouse_bot').find('warehouse_bot')
    
    # Path to config file
    config_file = PathJoinSubstitution([
        FindPackageShare('warehouse_bot'),
        'config',
        'warehouse_params.yaml'
    ])
    
    # Declare arguments
    num_robots_arg = DeclareLaunchArgument(
        'num_robots',
        default_value='3',
        description='Number of robots to spawn'
    )
    
    use_rviz_arg = DeclareLaunchArgument(
        'use_rviz',
        default_value='true',
        description='Launch RViz for visualization'
    )
    
    # Warehouse Manager Node
    warehouse_manager = Node(
        package='warehouse_bot',
        executable='warehouse_manager.py',
        name='warehouse_manager',
        output='screen',
        parameters=[config_file]
    )
    
    # Robot Controller Nodes
    robot_0 = Node(
        package='warehouse_bot',
        executable='robot_controller.py',
        name='robot_0',
        output='screen',
        parameters=[config_file]
    )
    
    robot_1 = Node(
        package='warehouse_bot',
        executable='robot_controller.py',
        name='robot_1',
        output='screen',
        parameters=[config_file]
    )
    
    robot_2 = Node(
        package='warehouse_bot',
        executable='robot_controller.py',
        name='robot_2',
        output='screen',
        parameters=[config_file]
    )
    
    # Task Client Node
    task_client = Node(
        package='warehouse_bot',
        executable='task_client.py',
        name='task_client',
        output='screen'
    )
    
    # Monitor Node
    monitor = Node(
        package='warehouse_bot',
        executable='monitor.py',
        name='monitor',
        output='screen'
    )
    
    # Static transform for map frame
    static_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='map_broadcaster',
        arguments=['0', '0', '0', '0', '0', '0', 'map', 'base_link']
    )
    
    # RViz Node (conditional)
    rviz_config = PathJoinSubstitution([
        FindPackageShare('warehouse_bot'),
        'rviz',
        'warehouse.rviz'
    ])
    
    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config],
        condition=conditions.IfCondition(LaunchConfiguration('use_rviz'))
    )
    
    return LaunchDescription([
        num_robots_arg,
        use_rviz_arg,
        warehouse_manager,
        robot_0,
        robot_1,
        robot_2,
        task_client,
        monitor,
        static_tf,
        # rviz  # Uncomment when RViz config is ready
    ])

#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from warehouse_bot.msg import RobotStatus, Package
from warehouse_bot.srv import AssignTask, GetAvailableRobots
import random
import math


class WarehouseManager(Node):
    def __init__(self):
        super().__init__('warehouse_manager')
        self.declare_parameter('warehouse_width', 20.0)
        self.declare_parameter('warehouse_height', 20.0)
        self.declare_parameter('max_robots', 3)
        self.warehouse_width = self.get_parameter('warehouse_width').value
        self.warehouse_height = self.get_parameter('warehouse_height').value
        self.max_robots = self.get_parameter('max_robots').value
        self.robot_statuses = {}
        self.pending_packages = []
        self.generate_initial_packages()
        self.create_subscription(RobotStatus, '/robot_status', self.status_callback, 10)
        self.create_service(AssignTask, 'assign_task', self.assign_task_callback)
        self.create_service(GetAvailableRobots, 'get_available_robots', self.get_available_robots_callback)
        self.package_pub = self.create_publisher(Package, '/packages', 10)
        self.create_timer(5.0, self.publish_packages)
        self.get_logger().info('Warehouse Manager initialized')

    def generate_initial_packages(self):
        for i in range(5):
            pkg = Package()
            pkg.package_id = 'PKG_' + str(i).zfill(3)
            pkg.weight = random.uniform(1.0, 10.0)
            pkg.pickup_x = random.uniform(0.0, self.warehouse_width)
            pkg.pickup_y = random.uniform(0.0, self.warehouse_height)
            pkg.delivery_x = random.uniform(0.0, self.warehouse_width)
            pkg.delivery_y = random.uniform(0.0, self.warehouse_height)
            pkg.priority = random.choice(['LOW', 'MEDIUM', 'HIGH'])
            self.pending_packages.append(pkg)

    def status_callback(self, msg):
        self.robot_statuses[msg.robot_id] = {
            'position': (msg.x, msg.y),
            'battery': msg.battery_level,
            'status': msg.status,
            'carrying': msg.carrying_package,
            'package_id': msg.package_id
        }

    def assign_task_callback(self, request, response):
        robot_id = request.robot_id
        package_id = request.package_id
        if robot_id not in self.robot_statuses:
            response.success = False
            response.message = 'Robot ' + robot_id + ' not found'
            return response
        robot = self.robot_statuses[robot_id]
        if robot['status'] != 'IDLE':
            response.success = False
            response.message = 'Robot ' + robot_id + ' is busy'
            return response
        target_pkg = None
        for pkg in self.pending_packages:
            if pkg.package_id == package_id:
                target_pkg = pkg
                break
        if target_pkg is None:
            response.success = False
            response.message = 'Package ' + package_id + ' not found'
            return response
        rx, ry = robot['position']
        d1 = math.sqrt((target_pkg.pickup_x - rx)**2 + (target_pkg.pickup_y - ry)**2)
        d2 = math.sqrt((target_pkg.delivery_x - target_pkg.pickup_x)**2 + (target_pkg.delivery_y - target_pkg.pickup_y)**2)
        estimated_time = (d1 + d2) / 1.0
        response.success = True
        response.message = 'Task assigned successfully'
        response.estimated_time = estimated_time
        return response

    def get_available_robots_callback(self, request, response):
        robot_ids = []
        availability = []
        for robot_id, info in self.robot_statuses.items():
            robot_ids.append(robot_id)
            availability.append(info['status'] == 'IDLE' and info['battery'] > 20.0)
        response.robot_ids = robot_ids
        response.availability = availability
        return response

    def publish_packages(self):
        for pkg in self.pending_packages:
            self.package_pub.publish(pkg)


def main(args=None):
    rclpy.init(args=args)
    node = WarehouseManager()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

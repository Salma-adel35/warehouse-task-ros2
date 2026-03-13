#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from warehouse_bot.msg import Package
from warehouse_bot.srv import GetAvailableRobots
from warehouse_bot.action import DeliverPackage


class TaskClient(Node):
    def __init__(self):
        super().__init__('task_client')
        self.packages = []
        self.action_clients = {}
        self.create_subscription(Package, '/packages', self.package_callback, 10)
        self.get_robots_client = self.create_client(GetAvailableRobots, 'get_available_robots')
        self.create_timer(10.0, self.assign_tasks)
        self.get_logger().info('Task Client started')

    def package_callback(self, msg):
        for pkg in self.packages:
            if pkg.package_id == msg.package_id:
                return
        self.packages.append(msg)
        self.get_logger().info('Received package: ' + msg.package_id)

    def assign_tasks(self):
        if not self.packages:
            return
        if not self.get_robots_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().warn('get_available_robots service not available')
            return
        request = GetAvailableRobots.Request()
        future = self.get_robots_client.call_async(request)
        future.add_done_callback(self.handle_available_robots)

    def handle_available_robots(self, future):
        try:
            response = future.result()
            available_robots = []
            for i in range(len(response.robot_ids)):
                if response.availability[i]:
                    available_robots.append(response.robot_ids[i])
            if not available_robots:
                self.get_logger().info('No robots available')
                return
            priority_order = {'HIGH': 0, 'MEDIUM': 1, 'LOW': 2}
            sorted_packages = sorted(self.packages, key=lambda p: priority_order.get(p.priority, 3))
            for i, robot_id in enumerate(available_robots):
                if i >= len(sorted_packages):
                    break
                package = sorted_packages[i]
                self.send_delivery_action(robot_id, package)
                self.packages.remove(package)
        except Exception as e:
            self.get_logger().error('Error: ' + str(e))

    def send_delivery_action(self, robot_id, package):
        action_name = robot_id + '/deliver_package'
        if action_name not in self.action_clients:
            self.action_clients[action_name] = ActionClient(self, DeliverPackage, action_name)
        action_client = self.action_clients[action_name]
        if not action_client.wait_for_server(timeout_sec=2.0):
            self.get_logger().warn('Action server not available: ' + action_name)
            return
        goal_msg = DeliverPackage.Goal()
        goal_msg.package_id = package.package_id
        goal_msg.pickup_x = package.pickup_x
        goal_msg.pickup_y = package.pickup_y
        goal_msg.delivery_x = package.delivery_x
        goal_msg.delivery_y = package.delivery_y
        self.get_logger().info('Sending goal to ' + robot_id + ' for ' + package.package_id)
        send_goal_future = action_client.send_goal_async(goal_msg, feedback_callback=self.feedback_callback)
        send_goal_future.add_done_callback(lambda future: self.goal_response_callback(future, robot_id, package.package_id))

    def goal_response_callback(self, future, robot_id, package_id):
        goal_handle = future.result()
        if not goal_handle.accepted:
            self.get_logger().warn('Goal rejected for ' + package_id)
            return
        self.get_logger().info('Goal accepted for ' + package_id)
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(lambda f: self.result_callback(f, robot_id, package_id))

    def feedback_callback(self, feedback_msg):
        feedback = feedback_msg.feedback
        self.get_logger().info(
            'State: ' + feedback.current_state +
            ' Distance: ' + str(round(feedback.distance_remaining, 1)) +
            ' Battery: ' + str(round(feedback.battery_remaining, 1)),
            throttle_duration_sec=2.0
        )

    def result_callback(self, future, robot_id, package_id):
        result = future.result().result
        if result.success:
            self.get_logger().info('Delivery success! Robot: ' + robot_id + ' Package: ' + package_id)
        else:
            self.get_logger().error('Delivery failed for ' + package_id)


def main(args=None):
    rclpy.init(args=args)
    node = TaskClient()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from rclpy.action import ActionServer, GoalResponse, CancelResponse
from rclpy.executors import MultiThreadedExecutor
from rclpy.callback_groups import ReentrantCallbackGroup
from warehouse_bot.msg import RobotStatus
from warehouse_bot.action import DeliverPackage
from visualization_msgs.msg import Marker
import math
import time
import threading


class RobotController(Node):
    def __init__(self):
        super().__init__('robot_controller')
        self.cb_group = ReentrantCallbackGroup()
        self.declare_parameter('robot_id', 'robot_0')
        self.declare_parameter('start_x', 0.0)
        self.declare_parameter('start_y', 0.0)
        self.declare_parameter('speed', 1.0)
        self.declare_parameter('battery_drain_rate', 0.1)
        self.robot_id = self.get_parameter('robot_id').value
        self.x = self.get_parameter('start_x').value
        self.y = self.get_parameter('start_y').value
        self.theta = 0.0
        self.speed = self.get_parameter('speed').value
        self.battery_drain_rate = self.get_parameter('battery_drain_rate').value
        self.battery_level = 100.0
        self.carrying_package = False
        self.package_id = ''
        self.status = 'IDLE'
        self.lock = threading.Lock()
        self.status_pub = self.create_publisher(RobotStatus, '/robot_status', 10)
        self.marker_pub = self.create_publisher(Marker, '/robot_markers', 10)
        self.action_server = ActionServer(
            self,
            DeliverPackage,
            self.robot_id + '/deliver_package',
            execute_callback=self.execute_callback,
            goal_callback=self.goal_callback,
            cancel_callback=self.cancel_callback,
            callback_group=self.cb_group
        )
        self.create_timer(0.1, self.publish_status)
        self.get_logger().info('Robot ' + self.robot_id + ' initialized')

    def goal_callback(self, goal_request):
        with self.lock:
            if self.status == 'IDLE' and self.battery_level > 20.0:
                self.get_logger().info('Goal accepted')
                return GoalResponse.ACCEPT
        self.get_logger().info('Goal rejected')
        return GoalResponse.REJECT

    def cancel_callback(self, goal_handle):
        return CancelResponse.ACCEPT

    async def execute_callback(self, goal_handle):
        feedback_msg = DeliverPackage.Feedback()
        request = goal_handle.request
        with self.lock:
            self.package_id = request.package_id
            self.status = 'MOVING_TO_PICKUP'
        success = self.move_to_position(
            request.pickup_x, request.pickup_y, goal_handle, feedback_msg, 'MOVING_TO_PICKUP')
        if not success:
            result = DeliverPackage.Result()
            result.success = False
            result.total_distance = 0.0
            result.total_time = 0.0
            return result
        with self.lock:
            self.status = 'LOADING'
        feedback_msg.current_state = 'LOADING'
        feedback_msg.distance_remaining = 0.0
        feedback_msg.battery_remaining = self.battery_level
        goal_handle.publish_feedback(feedback_msg)
        time.sleep(2.0)
        with self.lock:
            self.carrying_package = True
            self.status = 'MOVING_TO_DELIVERY'
        success = self.move_to_position(
            request.delivery_x, request.delivery_y, goal_handle, feedback_msg, 'MOVING_TO_DELIVERY')
        if not success:
            result = DeliverPackage.Result()
            result.success = False
            result.total_distance = 0.0
            result.total_time = 0.0
            return result
        with self.lock:
            self.status = 'UNLOADING'
        feedback_msg.current_state = 'UNLOADING'
        feedback_msg.distance_remaining = 0.0
        feedback_msg.battery_remaining = self.battery_level
        goal_handle.publish_feedback(feedback_msg)
        time.sleep(2.0)
        with self.lock:
            self.carrying_package = False
            self.package_id = ''
            self.status = 'IDLE'
        goal_handle.succeed()
        result = DeliverPackage.Result()
        result.success = True
        result.total_distance = math.sqrt(
            (request.delivery_x - request.pickup_x)**2 +
            (request.delivery_y - request.pickup_y)**2)
        result.total_time = 0.0
        return result

    def move_to_position(self, target_x, target_y, goal_handle, feedback_msg, state_name):
        while True:
            if goal_handle.is_cancel_requested:
                goal_handle.canceled()
                with self.lock:
                    self.status = 'IDLE'
                return False
            with self.lock:
                dx = target_x - self.x
                dy = target_y - self.y
                distance = math.sqrt(dx**2 + dy**2)
                if distance < 0.1:
                    return True
                angle = math.atan2(dy, dx)
                self.theta = angle
                step = min(self.speed * 0.1, distance)
                self.x += step * math.cos(angle)
                self.y += step * math.sin(angle)
                self.battery_level -= self.battery_drain_rate * 0.1
                self.battery_level = max(0.0, self.battery_level)
            feedback_msg.current_state = state_name
            feedback_msg.distance_remaining = distance
            feedback_msg.battery_remaining = self.battery_level
            goal_handle.publish_feedback(feedback_msg)
            time.sleep(0.1)

    def publish_status(self):
        with self.lock:
            x, y, theta = self.x, self.y, self.theta
            battery = self.battery_level
            carrying = self.carrying_package
            pkg_id = self.package_id
            status = self.status
        status_msg = RobotStatus()
        status_msg.robot_id = self.robot_id
        status_msg.x = x
        status_msg.y = y
        status_msg.theta = theta
        status_msg.battery_level = battery
        status_msg.carrying_package = carrying
        status_msg.package_id = pkg_id
        status_msg.status = status
        self.status_pub.publish(status_msg)
        marker = Marker()
        marker.header.frame_id = 'map'
        marker.header.stamp = self.get_clock().now().to_msg()
        marker.ns = 'robots'
        marker.id = int(self.robot_id.split('_')[1])
        marker.type = Marker.CYLINDER
        marker.action = Marker.ADD
        marker.pose.position.x = x
        marker.pose.position.y = y
        marker.pose.position.z = 0.5
        marker.pose.orientation.w = 1.0
        marker.scale.x = 0.5
        marker.scale.y = 0.5
        marker.scale.z = 1.0
        if status == 'IDLE':
            marker.color.r = 0.0
            marker.color.g = 1.0
            marker.color.b = 0.0
        elif 'MOVING' in status:
            marker.color.r = 0.0
            marker.color.g = 0.0
            marker.color.b = 1.0
        else:
            marker.color.r = 1.0
            marker.color.g = 1.0
            marker.color.b = 0.0
        marker.color.a = 1.0
        self.marker_pub.publish(marker)


def main(args=None):
    rclpy.init(args=args)
    node = RobotController()
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

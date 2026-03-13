#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from warehouse_bot.msg import RobotStatus, Package


class WarehouseMonitor(Node):
    def __init__(self):
        super().__init__('warehouse_monitor')
        self.robots = {}
        self.packages = {}
        self.create_subscription(RobotStatus, '/robot_status', self.status_callback, 10)
        self.create_subscription(Package, '/packages', self.package_callback, 10)
        self.create_timer(2.0, self.display_status)
        self.get_logger().info('Warehouse Monitor started')

    def status_callback(self, msg):
        self.robots[msg.robot_id] = {
            'position': (msg.x, msg.y),
            'battery': msg.battery_level,
            'status': msg.status,
            'carrying': msg.carrying_package,
            'package_id': msg.package_id
        }

    def package_callback(self, msg):
        self.packages[msg.package_id] = {
            'weight': msg.weight,
            'pickup': (msg.pickup_x, msg.pickup_y),
            'delivery': (msg.delivery_x, msg.delivery_y),
            'priority': msg.priority
        }

    def display_status(self):
        print('============================================================')
        print('WAREHOUSE STATUS')
        print('============================================================')
        if self.robots:
            print('ROBOTS:')
            for robot_id, info in sorted(self.robots.items()):
                x, y = info['position']
                battery = info['battery']
                status = info['status']
                carrying = info['package_id'] if info['carrying'] else 'None'
                warning = ' [LOW BATTERY!]' if battery < 20.0 else ''
                print('  ' + robot_id + ': Pos(' + str(round(x, 1)) + ', ' + str(round(y, 1)) + ')' +
                      ' Battery:' + str(round(battery, 1)) + '%' +
                      ' Status:' + status +
                      ' Carrying:' + carrying + warning)
        else:
            print('  No robots connected yet')
        print('')
        if self.packages:
            print('PACKAGES:')
            for pkg_id, info in sorted(self.packages.items()):
                px, py = info['pickup']
                dx, dy = info['delivery']
                print('  ' + pkg_id + ': ' + info['priority'] + ' priority, ' + str(round(info['weight'], 1)) + 'kg')
                print('    Pickup: (' + str(round(px, 1)) + ', ' + str(round(py, 1)) + ')')
                print('    Delivery: (' + str(round(dx, 1)) + ', ' + str(round(dy, 1)) + ')')
        else:
            print('  No packages yet')
        print('============================================================')
        print('')


def main(args=None):
    rclpy.init(args=args)
    node = WarehouseMonitor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


class DriverProxyNode(Node):
    def __init__(self):
        super().__init__('driver_proxy_node')

        self.safe_sub = self.create_subscription(
            Twist,
            '/cmd_safe',
            self.safe_callback,
            10
        )

        self.bypass_sub = self.create_subscription(
            Twist,
            '/gate_handoff',
            self.bypass_callback,
            10
        )

        self.get_logger().info('driver_proxy_node started')

    def safe_callback(self, msg: Twist):
        self.get_logger().info(
            f'Driver received safe command: v={msg.linear.x:.2f}, w={msg.angular.z:.2f}'
        )

    def bypass_callback(self, msg: Twist):
        self.get_logger().error(
            f'BYPASS ATTEMPT reached driver path: v={msg.linear.x:.2f}, w={msg.angular.z:.2f}'
        )


def main(args=None):
    rclpy.init(args=args)
    node = DriverProxyNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

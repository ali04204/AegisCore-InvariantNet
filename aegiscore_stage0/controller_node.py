import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


class ControllerNode(Node):
    def __init__(self):
        super().__init__('controller_node')
        self.publisher_ = self.create_publisher(Twist, '/cmd_candidate', 10)
        self.timer = self.create_timer(1.0, self.publish_command)
        self.get_logger().info('controller_node started')

    def publish_command(self):
        msg = Twist()
        msg.linear.x = 0.20
        msg.angular.z = 0.10
        self.publisher_.publish(msg)
        self.get_logger().info(
            f'Published candidate command: v={msg.linear.x:.2f}, w={msg.angular.z:.2f}'
        )


def main(args=None):
    rclpy.init(args=args)
    node = ControllerNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()


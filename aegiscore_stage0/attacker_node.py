import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


class AttackerNode(Node):
    def __init__(self):
        super().__init__('attacker_node')
        self.publisher_ = self.create_publisher(Twist, '/cmd_candidate', 10)
        self.timer = self.create_timer(2.5, self.publish_attack)
        self.get_logger().info('attacker_node started')

    def publish_attack(self):
        msg = Twist()
        msg.linear.x = 1.50
        msg.angular.z = 1.20
        self.publisher_.publish(msg)
        self.get_logger().warn(
            f'Published spoofed candidate command: v={msg.linear.x:.2f}, w={msg.angular.z:.2f}'
        )


def main(args=None):
    rclpy.init(args=args)
    node = AttackerNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

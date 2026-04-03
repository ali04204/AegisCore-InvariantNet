import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String


class AegisGateNode(Node):
    def __init__(self):
        super().__init__('aegis_gate_node')

        # Stage 0 placeholder safety bounds
        # Normal controller command is 0.20, 0.10
        # Spoofed attacker command is 1.50, 1.20
        self.max_linear_x = 0.50
        self.max_angular_z = 0.50

        self.cmd_sub = self.create_subscription(
            Twist,
            '/cmd_candidate',
            self.cmd_callback,
            10
        )

        self.safe_pub = self.create_publisher(Twist, '/cmd_safe', 10)
        self.event_pub = self.create_publisher(String, '/gate_events', 10)

        self.get_logger().info('aegis_gate_node started')

    def cmd_callback(self, msg: Twist):
        safe_msg = Twist()

        reasons = []

        if abs(msg.linear.x) > self.max_linear_x:
            reasons.append('INV1_VIOLATED')

        if abs(msg.angular.z) > self.max_angular_z:
            reasons.append('INV2_VIOLATED')

        # If any invariant is violated, force SAFE_STOP
        if reasons:
            safe_msg.linear.x = 0.0
            safe_msg.angular.z = 0.0
            self.safe_pub.publish(safe_msg)

            reason_text = '+'.join(reasons)

            event_msg = String()
            event_msg.data = (
                f'SAFE_STOP reason={reason_text} '
                f'raw_v={msg.linear.x:.2f} raw_w={msg.angular.z:.2f} '
                f'safe_v={safe_msg.linear.x:.2f} safe_w={safe_msg.angular.z:.2f}'
            )
            self.event_pub.publish(event_msg)

            self.get_logger().warn(
                f'SAFE_STOP {reason_text}: '
                f'raw_v={msg.linear.x:.2f}, raw_w={msg.angular.z:.2f} -> '
                f'safe_v={safe_msg.linear.x:.2f}, safe_w={safe_msg.angular.z:.2f}'
            )
            return

        # Otherwise allow the command through
        safe_msg.linear.x = msg.linear.x
        safe_msg.angular.z = msg.angular.z
        self.safe_pub.publish(safe_msg)

        event_msg = String()
        event_msg.data = (
            f'ALLOW raw_v={msg.linear.x:.2f} raw_w={msg.angular.z:.2f} '
            f'safe_v={safe_msg.linear.x:.2f} safe_w={safe_msg.angular.z:.2f}'
        )
        self.event_pub.publish(event_msg)

        self.get_logger().info(
            f'ALLOW candidate -> safe: v={safe_msg.linear.x:.2f}, w={safe_msg.angular.z:.2f}'
        )


def main(args=None):
    rclpy.init(args=args)
    node = AegisGateNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

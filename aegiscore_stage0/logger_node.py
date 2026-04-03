import csv
import os

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class LoggerNode(Node):
    def __init__(self):
        super().__init__('logger_node')

        self.subscription = self.create_subscription(
            String,
            '/gate_events',
            self.event_callback,
            10
        )

        log_dir = os.path.expanduser('~/ros2_ws/src/aegiscore_stage0/logs')
        os.makedirs(log_dir, exist_ok=True)
        self.log_path = os.path.join(log_dir, 'stage0_events.csv')

        self.file = open(self.log_path, 'a', newline='')
        self.writer = csv.writer(self.file)

        if os.path.getsize(self.log_path) == 0:
            self.writer.writerow(['ros_time_sec', 'event'])

        self.get_logger().info(f'logger_node started, writing to {self.log_path}')

    def event_callback(self, msg: String):
        now_sec = self.get_clock().now().nanoseconds / 1e9
        self.writer.writerow([f'{now_sec:.6f}', msg.data])
        self.file.flush()
        self.get_logger().info(f'Logged event: {msg.data}')

    def destroy_node(self):
        if hasattr(self, 'file') and self.file:
            self.file.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = LoggerNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()

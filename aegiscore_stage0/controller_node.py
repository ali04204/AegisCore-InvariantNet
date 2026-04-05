#!/usr/bin/env python3

import json
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from .constants import REQUIRED_SCOPE, DEFAULT_TTL_MS


def now_ms() -> int:
    return time.time_ns() // 1_000_000


class ControllerNode(Node):
    def __init__(self):
        super().__init__("controller_node")

        self.pub = self.create_publisher(String, "/cmd_candidate", 10)
        self.nonce = 0
        self.pass_id = "lease_controller_1"

        self.declare_parameter("inject_delay_sec", 0.0)
        self.timer = self.create_timer(0.5, self.publish_candidate)
        self.get_logger().info("Controller node started. Publishing valid leased commands...")

    def publish_candidate(self) -> None:
        now = now_ms()
        self.nonce += 1

        envelope = {
            "pass_id": self.pass_id,
            "controller_id": "controller_node",
            "scope": REQUIRED_SCOPE,
            "issued_at_ms": now,
            "expires_at_ms": now + DEFAULT_TTL_MS,
            "nonce": self.nonce,
            "alg_id": "NONE",
            "constraints_profile": "default",
            "cmd": {
                "v": 0.2,
                "w": 0.1
            }
        }

        msg = String()
        msg.data = json.dumps(envelope)

        delay_sec = float(self.get_parameter("inject_delay_sec").value)
        if delay_sec > 0.0:
            time.sleep(delay_sec)

        self.pub.publish(msg)
        self.get_logger().info(f"Published nonce={self.nonce} delay_sec={delay_sec:.3f}")


def main(args=None) -> None:
    rclpy.init(args=args)
    node = ControllerNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

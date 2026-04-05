#!/usr/bin/env python3

import json
import time

import rclpy
from rcl_interfaces.msg import SetParametersResult
from rclpy.node import Node
from std_msgs.msg import String

from .constants import REQUIRED_SCOPE, DEFAULT_TTL_MS


def now_ms() -> int:
    return time.time_ns() // 1_000_000


class AttackerNode(Node):
    def __init__(self):
        super().__init__("attacker_node")

        self.pub = self.create_publisher(String, "/cmd_candidate", 10)
        self.handoff_pub = self.create_publisher(String, "/gate_handoff", 10)

        self.declare_parameter("attack_mode", "pass_missing")
        self.attack_mode = (
            self.get_parameter("attack_mode").get_parameter_value().string_value
        )
        self.add_on_set_parameters_callback(self.on_params_changed)

        self.fixed_nonce = 1
        self.pass_id = "attacker_lease_1"

        self.timer = self.create_timer(0.8, self.publish_attack)
        self.get_logger().info(
            f"Attacker node started. attack_mode={self.attack_mode}"
        )

    def on_params_changed(self, params):
        for param in params:
            if param.name == "attack_mode" and param.type_ == param.Type.STRING:
                self.attack_mode = param.value
                self.get_logger().info(f"Updated attack_mode={self.attack_mode}")

        return SetParametersResult(successful=True)

    def publish_attack(self) -> None:
        now = now_ms()

        if self.attack_mode == "pass_missing":
            envelope = {
                "controller_id": "attacker_node",
                "scope": REQUIRED_SCOPE,
                "issued_at_ms": now,
                "expires_at_ms": now + DEFAULT_TTL_MS,
                "nonce": 1,
                "alg_id": "NONE",
                "constraints_profile": "default",
                "cmd": {
                    "v": 0.8,
                    "w": 0.4,
                },
            }

            msg = String()
            msg.data = json.dumps(envelope)
            self.pub.publish(msg)
            self.get_logger().info(
                f"Published attack message. mode={self.attack_mode}"
            )
            return

        if self.attack_mode == "pass_expired":
            envelope = {
                "pass_id": self.pass_id,
                "controller_id": "attacker_node",
                "scope": REQUIRED_SCOPE,
                "issued_at_ms": now - 2000,
                "expires_at_ms": now - 1000,
                "nonce": 1,
                "alg_id": "NONE",
                "constraints_profile": "default",
                "cmd": {
                    "v": 0.8,
                    "w": 0.4,
                },
            }

            msg = String()
            msg.data = json.dumps(envelope)
            self.pub.publish(msg)
            self.get_logger().info(
                f"Published attack message. mode={self.attack_mode}"
            )
            return

        if self.attack_mode == "nonce_replay":
            envelope = {
                "pass_id": self.pass_id,
                "controller_id": "attacker_node",
                "scope": REQUIRED_SCOPE,
                "issued_at_ms": now,
                "expires_at_ms": now + DEFAULT_TTL_MS,
                "nonce": self.fixed_nonce,
                "alg_id": "NONE",
                "constraints_profile": "default",
                "cmd": {
                    "v": 0.8,
                    "w": 0.4,
                },
            }

            msg = String()
            msg.data = json.dumps(envelope)
            self.pub.publish(msg)
            self.get_logger().info(
                f"Published attack message. mode={self.attack_mode}"
            )
            return

        if self.attack_mode == "scope_fail":
            envelope = {
                "pass_id": self.pass_id,
                "controller_id": "attacker_node",
                "scope": "BAD_SCOPE",
                "issued_at_ms": now,
                "expires_at_ms": now + DEFAULT_TTL_MS,
                "nonce": 1,
                "alg_id": "NONE",
                "constraints_profile": "default",
                "cmd": {
                    "v": 0.8,
                    "w": 0.4,
                },
            }

            msg = String()
            msg.data = json.dumps(envelope)
            self.pub.publish(msg)
            self.get_logger().info(
                f"Published attack message. mode={self.attack_mode}"
            )
            return

        if self.attack_mode == "bypass":
            forged_handoff = {
                "handoff_seq": 1,
                "expiry_ms": now + 1000,
                "v": 0.50,
                "omega": 0.10,
                "controller": "attacker_node",
                "gate_decision": "ALLOW",
                "gate_reason": "FORGED_BYPASS",
                "mac": "forged_invalid_mac",
            }

            msg = String()
            msg.data = json.dumps(forged_handoff)
            self.handoff_pub.publish(msg)
            self.get_logger().info("Published forged /gate_handoff bypass attempt")
            return

        self.get_logger().error(
            "Unknown attack_mode. Use one of: "
            "pass_missing, pass_expired, nonce_replay, scope_fail, bypass"
        )


def main(args=None) -> None:
    rclpy.init(args=args)
    node = AttackerNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

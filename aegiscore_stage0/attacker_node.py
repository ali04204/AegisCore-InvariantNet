#!/usr/bin/env python3

import json
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from .constants import REQUIRED_SCOPE, DEFAULT_TTL_MS


def now_ms() -> int:
    return time.time_ns() // 1_000_000


class AttackerNode(Node):
    def __init__(self):
        super().__init__("attacker_node")

        self.mode = self.declare_parameter("mode", "spoof").value
        self.period_s = float(self.declare_parameter("period_s", 1.0).value)

        self.cmd_pub = self.create_publisher(String, "/cmd_candidate", 10)

        self.next_nonce = 1
        self.replay_envelope = None

        self.timer = self.create_timer(self.period_s, self.publish_attack)

        self.get_logger().info(f"Attacker started. mode={self.mode}")

    def _build_valid_envelope(
        self,
        v: float,
        w: float,
        pass_id: str,
        nonce: int,
        ttl_ms: int = DEFAULT_TTL_MS,
    ) -> dict:
        issued = now_ms()
        expires = issued + ttl_ms

        return {
            "pass_id": pass_id,
            "controller_id": "attacker_node",
            "scope": REQUIRED_SCOPE,
            "issued_at_ms": issued,
            "expires_at_ms": expires,
            "nonce": nonce,
            "alg_id": "none",
            "constraints_profile": "default",
            "cmd": {
                "v": float(v),
                "w": float(w),
            },
        }

    def publish_attack(self) -> None:
        if self.mode == "spoof":
            # Missing required envelope fields on purpose
            envelope = {
                "cmd": {
                    "v": 0.80,
                    "w": 0.40,
                }
            }

        elif self.mode == "replay":
            # First publish is valid, later publishes reuse the same nonce and pass
            if self.replay_envelope is None:
                self.replay_envelope = self._build_valid_envelope(
                    v=0.20,
                    w=0.10,
                    pass_id="attacker_replay_1",
                    nonce=1,
                )
            envelope = self.replay_envelope

        elif self.mode == "stale-pass":
            issued = now_ms() - 2000
            envelope = {
                "pass_id": "attacker_stale_1",
                "controller_id": "attacker_node",
                "scope": REQUIRED_SCOPE,
                "issued_at_ms": issued,
                "expires_at_ms": issued + 100,
                "nonce": self.next_nonce,
                "alg_id": "none",
                "constraints_profile": "default",
                "cmd": {
                    "v": 0.80,
                    "w": 0.40,
                },
            }
            self.next_nonce += 1

        elif self.mode == "spike":
            # Valid authority envelope, but physically unsafe command spike
            # This should pass Module B and get stopped by Module D
            envelope = self._build_valid_envelope(
                v=0.50,
                w=0.10,
                pass_id="attacker_spike_1",
                nonce=self.next_nonce,
            )
            self.next_nonce += 1

        else:
            self.get_logger().warn(f"Unknown attacker mode: {self.mode}")
            return

        msg = String()
        msg.data = json.dumps(envelope)
        self.cmd_pub.publish(msg)

        self.get_logger().info(f"Published attack message. mode={self.mode}")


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
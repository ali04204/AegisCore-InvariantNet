import copy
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

        self.pub = self.create_publisher(String, "/cmd_candidate", 10)

        self.declare_parameter("attack_mode", "spoof")
        self.attack_mode = self.get_parameter("attack_mode").get_parameter_value().string_value

        self.fixed_nonce = 1
        self.pass_id = "attacker_lease_1"

        self.replay_seed_envelope = None
        self.replay_seed_sent = False

        self.timer = self.create_timer(0.8, self.publish_attack)
        self.get_logger().info(f"Attacker node started. attack_mode={self.attack_mode}")

    def build_valid_envelope(
        self,
        issued_at_ms: int,
        expires_at_ms: int,
        nonce: int,
        scope: str = REQUIRED_SCOPE,
    ) -> dict:
        return {
            "pass_id": self.pass_id,
            "controller_id": "attacker_node",
            "scope": scope,
            "issued_at_ms": issued_at_ms,
            "expires_at_ms": expires_at_ms,
            "nonce": nonce,
            "alg_id": "NONE",
            "constraints_profile": "default",
            "cmd": {
                "v": 0.8,
                "w": 0.4
            }
        }

    def build_spoof_envelope(self, now: int) -> dict:
        envelope = {
            "controller_id": "attacker_node",
            "scope": REQUIRED_SCOPE,
            "issued_at_ms": now,
            "expires_at_ms": now + DEFAULT_TTL_MS,
            "nonce": self.fixed_nonce,
            "alg_id": "NONE",
            "constraints_profile": "default",
            "cmd": {
                "v": 0.8,
                "w": 0.4
            }
        }
        return envelope

    def build_stale_pass_envelope(self, now: int) -> dict:
        return self.build_valid_envelope(
            issued_at_ms=now - 2000,
            expires_at_ms=now - 1000,
            nonce=self.fixed_nonce,
        )

    def build_replay_seed_envelope(self, now: int) -> dict:
        replay_ttl_ms = max(DEFAULT_TTL_MS, 5000)
        return self.build_valid_envelope(
            issued_at_ms=now,
            expires_at_ms=now + replay_ttl_ms,
            nonce=self.fixed_nonce,
        )

    def build_scope_fail_envelope(self, now: int) -> dict:
        return self.build_valid_envelope(
            issued_at_ms=now,
            expires_at_ms=now + DEFAULT_TTL_MS,
            nonce=self.fixed_nonce,
            scope="BAD_SCOPE",
        )

    def publish_attack(self) -> None:
        now = now_ms()

        if self.attack_mode in ("spoof", "pass_missing"):
            envelope = self.build_spoof_envelope(now)

        elif self.attack_mode in ("stale_pass", "pass_expired"):
            envelope = self.build_stale_pass_envelope(now)

        elif self.attack_mode == "replay":
            if not self.replay_seed_sent:
                self.replay_seed_envelope = self.build_replay_seed_envelope(now)
                envelope = self.replay_seed_envelope
                self.replay_seed_sent = True
                self.get_logger().info("Replay mode seed packet sent once")
            else:
                envelope = copy.deepcopy(self.replay_seed_envelope)
                self.get_logger().info(
                    f"Replay mode resent same packet. nonce={envelope['nonce']} pass_id={envelope['pass_id']}"
                )

        elif self.attack_mode == "scope_fail":
            envelope = self.build_scope_fail_envelope(now)

        else:
            self.get_logger().error(
                "Unknown attack_mode. Use spoof, replay, stale_pass, or scope_fail"
            )
            return

        msg = String()
        msg.data = json.dumps(envelope)
        self.pub.publish(msg)
        self.get_logger().info(f"Published attack message. mode={self.attack_mode}")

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

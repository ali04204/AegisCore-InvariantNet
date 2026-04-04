#!/usr/bin/env python3

import json
import time

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String

from .constants import (
    REQUIRED_SCOPE,
    ALLOW,
    SAFE_STOP,
    AUTH_FAIL,
    PASS_MISSING,
    PASS_EXPIRED,
    NONCE_REPLAY,
    SCOPE_FAIL,
    REQUIRED_ENVELOPE_FIELDS,
)


def now_ms() -> int:
    return time.time_ns() // 1_000_000


class AegisGateNode(Node):
    def __init__(self):
        super().__init__("aegis_gate_node")

        self.last_nonce_by_authority = {}

        self.cmd_sub = self.create_subscription(
            String,
            "/cmd_candidate",
            self.on_candidate,
            10,
        )

        self.cmd_safe_pub = self.create_publisher(Twist, "/cmd_safe", 10)
        self.gate_events_pub = self.create_publisher(String, "/gate_events", 10)

        self.get_logger().info("Aegis gate started. Waiting for candidate commands...")

    def publish_safe_stop(
        self,
        reason: str,
        raw_v: float = 0.0,
        raw_w: float = 0.0,
        controller_id: str = "NA",
        pass_id: str = "NA",
        nonce: int = -1,
    ) -> None:
        safe = Twist()
        self.cmd_safe_pub.publish(safe)

        event = String()
        event.data = (
            f"{SAFE_STOP} reason={reason} controller={controller_id} "
            f"pass={pass_id} nonce={nonce} raw_v={raw_v:.2f} raw_w={raw_w:.2f} "
            f"safe_v=0.00 safe_w=0.00"
        )
        self.gate_events_pub.publish(event)
        self.get_logger().warn(event.data)

    def publish_allow(
        self,
        v: float,
        w: float,
        controller_id: str,
        pass_id: str,
        nonce: int,
    ) -> None:
        safe = Twist()
        safe.linear.x = float(v)
        safe.angular.z = float(w)
        self.cmd_safe_pub.publish(safe)

        event = String()
        event.data = (
            f"{ALLOW} controller={controller_id} pass={pass_id} nonce={nonce} "
            f"raw_v={v:.2f} raw_w={w:.2f} safe_v={v:.2f} safe_w={w:.2f}"
        )
        self.gate_events_pub.publish(event)
        self.get_logger().info(event.data)

    def on_candidate(self, msg: String) -> None:
        raw_v = 0.0
        raw_w = 0.0
        controller_id = "NA"
        pass_id = "NA"
        nonce = -1

        try:
            try:
                envelope = json.loads(msg.data)
            except json.JSONDecodeError:
                self.publish_safe_stop(AUTH_FAIL)
                return

            missing = [field for field in REQUIRED_ENVELOPE_FIELDS if field not in envelope]
            if missing:
                self.publish_safe_stop(PASS_MISSING)
                return

            controller_id = str(envelope["controller_id"])
            pass_id = str(envelope["pass_id"])
            scope = str(envelope["scope"])
            expires_at_ms = int(envelope["expires_at_ms"])
            nonce = int(envelope["nonce"])

            cmd = envelope["cmd"]
            raw_v = float(cmd["v"])
            raw_w = float(cmd["w"])

            if scope != REQUIRED_SCOPE:
                self.publish_safe_stop(SCOPE_FAIL, raw_v, raw_w, controller_id, pass_id, nonce)
                return

            if now_ms() > expires_at_ms:
                self.publish_safe_stop(PASS_EXPIRED, raw_v, raw_w, controller_id, pass_id, nonce)
                return

            authority_key = f"{controller_id}:{pass_id}"
            last_nonce = self.last_nonce_by_authority.get(authority_key, -1)
            if nonce <= last_nonce:
                self.publish_safe_stop(NONCE_REPLAY, raw_v, raw_w, controller_id, pass_id, nonce)
                return

            self.last_nonce_by_authority[authority_key] = nonce
            self.publish_allow(raw_v, raw_w, controller_id, pass_id, nonce)

        except Exception as exc:
            self.get_logger().error(f"Gate callback crashed: {repr(exc)}")
            self.publish_safe_stop(AUTH_FAIL, raw_v, raw_w, controller_id, pass_id, nonce)

def main(args=None) -> None:
    rclpy.init(args=args)
    node = AegisGateNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()

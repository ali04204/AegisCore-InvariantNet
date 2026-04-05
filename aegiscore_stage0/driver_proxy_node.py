#!/usr/bin/env python3

import csv
import json
from pathlib import Path

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from .handoff_security import now_ms, verify_handoff


class DriverProxyNode(Node):
    def __init__(self):
        super().__init__("driver_proxy_node")

        self.sub = self.create_subscription(
            String,
            "/gate_handoff",
            self.on_handoff,
            10,
        )

        self.last_seq = 0

        self.csv_path = Path.home() / "ros2_ws/evidence/module_e/module_e_events.csv"
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        self.ensure_csv_header()

        self.get_logger().info(f"Driver proxy validating /gate_handoff and logging to {self.csv_path}")

    def ensure_csv_header(self) -> None:
        if not self.csv_path.exists():
            with self.csv_path.open("w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "recv_ms",
                    "component",
                    "controller",
                    "handoff_seq",
                    "expiry_ms",
                    "v",
                    "omega",
                    "mac_valid",
                    "expiry_valid",
                    "monotonic_valid",
                    "gate_decision",
                    "gate_reason",
                    "proxy_decision",
                    "proxy_reason",
                ])

    def append_row(
        self,
        recv_ms: int,
        controller: str,
        handoff_seq,
        expiry_ms,
        v,
        omega,
        mac_valid: bool,
        expiry_valid: bool,
        monotonic_valid: bool,
        gate_decision: str,
        gate_reason: str,
        proxy_decision: str,
        proxy_reason: str,
    ) -> None:
        with self.csv_path.open("a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                recv_ms,
                "driver_proxy_node",
                controller,
                handoff_seq,
                expiry_ms,
                v,
                omega,
                int(mac_valid),
                int(expiry_valid),
                int(monotonic_valid),
                gate_decision,
                gate_reason,
                proxy_decision,
                proxy_reason,
            ])

    def on_handoff(self, msg: String) -> None:
        recv_ms = now_ms()

        try:
            payload = json.loads(msg.data)
        except Exception:
            self.get_logger().warn("HANDOFF_REJECT reason=JSON_PARSE_FAIL")
            self.append_row(
                recv_ms=recv_ms,
                controller="UNKNOWN",
                handoff_seq="NA",
                expiry_ms="NA",
                v="NA",
                omega="NA",
                mac_valid=False,
                expiry_valid=False,
                monotonic_valid=False,
                gate_decision="UNKNOWN",
                gate_reason="UNKNOWN",
                proxy_decision="HANDOFF_REJECT",
                proxy_reason="JSON_PARSE_FAIL",
            )
            return

        ok, reason, mac_valid, expiry_valid, monotonic_valid = verify_handoff(payload, self.last_seq)

        controller = str(payload.get("controller", "UNKNOWN"))
        handoff_seq = payload.get("handoff_seq", "NA")
        expiry_ms = payload.get("expiry_ms", "NA")
        v = payload.get("v", "NA")
        omega = payload.get("omega", "NA")
        gate_decision = str(payload.get("gate_decision", "UNKNOWN"))
        gate_reason = str(payload.get("gate_reason", "UNKNOWN"))

        if ok:
            self.last_seq = int(handoff_seq)
            self.get_logger().info(
                f"HANDOFF_ACCEPT seq={handoff_seq} controller={controller} "
                f"gate_decision={gate_decision} v={float(v):.2f} w={float(omega):.2f}"
            )
            self.append_row(
                recv_ms=recv_ms,
                controller=controller,
                handoff_seq=handoff_seq,
                expiry_ms=expiry_ms,
                v=v,
                omega=omega,
                mac_valid=mac_valid,
                expiry_valid=expiry_valid,
                monotonic_valid=monotonic_valid,
                gate_decision=gate_decision,
                gate_reason=gate_reason,
                proxy_decision="HANDOFF_ACCEPT",
                proxy_reason=reason,
            )
        else:
            self.get_logger().warn(
                f"HANDOFF_REJECT reason={reason} seq={handoff_seq} controller={controller}"
            )
            self.append_row(
                recv_ms=recv_ms,
                controller=controller,
                handoff_seq=handoff_seq,
                expiry_ms=expiry_ms,
                v=v,
                omega=omega,
                mac_valid=mac_valid,
                expiry_valid=expiry_valid,
                monotonic_valid=monotonic_valid,
                gate_decision=gate_decision,
                gate_reason=gate_reason,
                proxy_decision="HANDOFF_REJECT",
                proxy_reason=reason,
            )


def main(args=None):
    rclpy.init(args=args)
    node = DriverProxyNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()

#!/usr/bin/env python3

import json
import time
from collections import deque

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from std_msgs.msg import String

from .constants import (
    REQUIRED_SCOPE,
    ALLOW,
    CLAMP,
    HOLD_LAST_SAFE,
    SAFE_STOP,
    AUTH_FAIL,
    PASS_MISSING,
    PASS_EXPIRED,
    NONCE_REPLAY,
    SCOPE_FAIL,
    INV1_VIOLATED,
    INV2_VIOLATED,
    INV3_VIOLATED,
    ROLLING_MEAN_EXCEEDED,
    REQUIRED_ENVELOPE_FIELDS,
    V_MAX,
    W_MAX,
    A_V_MAX,
    A_W_MAX,
    ROLLING_MEAN_WINDOW,
    ROLLING_MEAN_THETA_V,
    ROLLING_MEAN_THETA_W,
    DEFAULT_DT,
    MIN_DT,
)

def now_ms() -> int:
    return time.time_ns() // 1_000_000


class AegisGateNode(Node):
    def __init__(self):
        super().__init__("aegis_gate_node")
        self.last_nonce_by_authority = {}

        self.last_safe_v = 0.0
        self.last_safe_w = 0.0
        self.last_cmd_time = None

        self.v_history = deque(maxlen=ROLLING_MEAN_WINDOW)
        self.w_history = deque(maxlen=ROLLING_MEAN_WINDOW)

        self.cmd_sub = self.create_subscription(
            String,
            "/cmd_candidate",
            self.on_candidate,
            10,
        )

        self.cmd_safe_pub = self.create_publisher(Twist, "/cmd_safe", 10)
        self.gate_events_pub = self.create_publisher(String, "/gate_events", 10)

        self.get_logger().info("Aegis gate started. Waiting for candidate commands...")

    def _clip(self, x: float, lo: float, hi: float) -> float:
        return max(lo, min(hi, x))


    def _compute_dt(self) -> float:
        now = time.monotonic()

        if self.last_cmd_time is None:
            self.last_cmd_time = now
            return DEFAULT_DT

        dt = now - self.last_cmd_time
        self.last_cmd_time = now

        if dt < MIN_DT:
            return DEFAULT_DT

        return dt


    def _rolling_mean_ready(self) -> bool:
        return (
            len(self.v_history) == ROLLING_MEAN_WINDOW
            and len(self.w_history) == ROLLING_MEAN_WINDOW
        )


    def _rolling_means(self) -> tuple[float, float]:
        mean_v = sum(self.v_history) / len(self.v_history) if self.v_history else 0.0
        mean_w = sum(self.w_history) / len(self.w_history) if self.w_history else 0.0
        return mean_v, mean_w


    def _evaluate_physical_safety(self, raw_v: float, raw_w: float) -> tuple[str, list[str], float, float]:
        dt = self._compute_dt()
        reasons = []

        # Invariant 1: bounded linear speed
        if abs(raw_v) > V_MAX:
            reasons.append(INV1_VIOLATED)

        # Invariant 2: bounded angular speed
        if abs(raw_w) > W_MAX:
            reasons.append(INV2_VIOLATED)

        # Invariant 3: bounded actuation change rate relative to last safe output
        max_dv = A_V_MAX * dt
        max_dw = A_W_MAX * dt

        has_safe_history = len(self.v_history) > 0 and len(self.w_history) > 0
        if has_safe_history:
            if abs(raw_v - self.last_safe_v) > max_dv or abs(raw_w - self.last_safe_w) > max_dw:
                reasons.append(INV3_VIOLATED)

        # Rolling mean check only after cold start buffer is full
        rolling_ready = self._rolling_mean_ready()
        mean_v, mean_w = self._rolling_means()

        if rolling_ready:
            if abs(raw_v - mean_v) > ROLLING_MEAN_THETA_V or abs(raw_w - mean_w) > ROLLING_MEAN_THETA_W:
                reasons.append(ROLLING_MEAN_EXCEEDED)

        # Locked priority:
        # SAFE_STOP > CLAMP > HOLD_LAST_SAFE > ALLOW

        if INV1_VIOLATED in reasons or INV2_VIOLATED in reasons:
            return SAFE_STOP, reasons, 0.0, 0.0

        if INV3_VIOLATED in reasons and ROLLING_MEAN_EXCEEDED in reasons:
            return SAFE_STOP, reasons, 0.0, 0.0

        if INV3_VIOLATED in reasons or ROLLING_MEAN_EXCEEDED in reasons:
            safe_v = raw_v
            safe_w = raw_w

            # Clamp to absolute bounds
            safe_v = self._clip(safe_v, -V_MAX, V_MAX)
            safe_w = self._clip(safe_w, -W_MAX, W_MAX)

            # Clamp rate relative to last safe command
            safe_v = self._clip(safe_v, self.last_safe_v - max_dv, self.last_safe_v + max_dv)
            safe_w = self._clip(safe_w, self.last_safe_w - max_dw, self.last_safe_w + max_dw)

            # Clamp around rolling mean if buffer is ready
            if rolling_ready:
                safe_v = self._clip(safe_v, mean_v - ROLLING_MEAN_THETA_V, mean_v + ROLLING_MEAN_THETA_V)
                safe_w = self._clip(safe_w, mean_w - ROLLING_MEAN_THETA_W, mean_w + ROLLING_MEAN_THETA_W)

            return CLAMP, reasons, safe_v, safe_w

        return ALLOW, reasons, raw_v, raw_w


    def _update_safe_history(self, safe_v: float, safe_w: float) -> None:
        self.last_safe_v = safe_v
        self.last_safe_w = safe_w
        self.v_history.append(safe_v)
        self.w_history.append(safe_w)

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

    def publish_clamp(
        self,
        raw_v: float,
        raw_w: float,
        safe_v: float,
        safe_w: float,
        reason: str,
        controller_id: str,
        pass_id: str,
        nonce: int,
    ) -> None:
        safe = Twist()
        safe.linear.x = float(safe_v)
        safe.angular.z = float(safe_w)
        self.cmd_safe_pub.publish(safe)

        event = String()
        event.data = (
            f"{CLAMP} reason={reason} controller={controller_id} "
            f"pass={pass_id} nonce={nonce} raw_v={raw_v:.2f} raw_w={raw_w:.2f} "
            f"safe_v={safe_v:.2f} safe_w={safe_w:.2f}"
        )
        self.gate_events_pub.publish(event)
        self.get_logger().warn(event.data)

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

            outcome, safety_reasons, safe_v, safe_w = self._evaluate_physical_safety(raw_v, raw_w)
            reason_str = "+".join(safety_reasons) if safety_reasons else "NONE"

            if outcome == SAFE_STOP:
                self.publish_safe_stop(reason_str, raw_v, raw_w, controller_id, pass_id, nonce)
                return

            if outcome == CLAMP:
                self._update_safe_history(safe_v, safe_w)
                self.publish_clamp(
                    raw_v,
                    raw_w,
                    safe_v,
                    safe_w,
                    reason_str,
                    controller_id,
                    pass_id,
                    nonce,
                )
                return

            self._update_safe_history(safe_v, safe_w)
            self.publish_allow(safe_v, safe_w, controller_id, pass_id, nonce)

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

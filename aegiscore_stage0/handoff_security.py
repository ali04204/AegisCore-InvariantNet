import hashlib
import hmac
import time
from typing import Dict, Tuple


HANDOFF_SECRET = b"aegiscore_stage0_demo_secret"
HANDOFF_TTL_MS = 200


def now_ms() -> int:
    return time.time_ns() // 1_000_000


def canonical_payload(handoff_seq: int, expiry_ms: int, v: float, omega: float) -> bytes:
    return f"{handoff_seq}|{expiry_ms}|{float(v):.6f}|{float(omega):.6f}".encode("utf-8")


def compute_mac(handoff_seq: int, expiry_ms: int, v: float, omega: float) -> str:
    return hmac.new(
        HANDOFF_SECRET,
        canonical_payload(handoff_seq, expiry_ms, v, omega),
        hashlib.sha256,
    ).hexdigest()


def build_handoff(
    handoff_seq: int,
    v: float,
    omega: float,
    controller: str,
    gate_decision: str,
    gate_reason: str,
) -> Dict:
    expiry_ms = now_ms() + HANDOFF_TTL_MS
    v = round(float(v), 6)
    omega = round(float(omega), 6)
    return {
        "handoff_seq": int(handoff_seq),
        "expiry_ms": int(expiry_ms),
        "v": v,
        "omega": omega,
        "controller": controller,
        "gate_decision": gate_decision,
        "gate_reason": gate_reason,
        "mac": compute_mac(handoff_seq, expiry_ms, v, omega),
    }


def verify_handoff(msg: Dict, last_seq: int) -> Tuple[bool, str, bool, bool, bool]:
    required = [
        "handoff_seq",
        "expiry_ms",
        "v",
        "omega",
        "mac",
    ]
    for key in required:
        if key not in msg:
            return False, f"MISSING_{key.upper()}", False, False, False

    try:
        handoff_seq = int(msg["handoff_seq"])
        expiry_ms = int(msg["expiry_ms"])
        v = float(msg["v"])
        omega = float(msg["omega"])
        mac = str(msg["mac"])
    except Exception:
        return False, "FIELD_PARSE_FAIL", False, False, False

    expected = compute_mac(handoff_seq, expiry_ms, v, omega)
    mac_valid = hmac.compare_digest(mac, expected)
    if not mac_valid:
        return False, "HMAC_FAIL", False, True, True

    expiry_valid = now_ms() <= expiry_ms
    if not expiry_valid:
        return False, "HANDOFF_EXPIRED", True, False, True

    monotonic_valid = handoff_seq > last_seq
    if not monotonic_valid:
        return False, "HANDOFF_REPLAY", True, True, False

    return True, "HANDOFF_OK", True, True, True

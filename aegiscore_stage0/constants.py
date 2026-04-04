REQUIRED_SCOPE = "CMD_VEL"
DEFAULT_TTL_MS = 800

ALLOW = "ALLOW"
SAFE_STOP = "SAFE_STOP"

AUTH_FAIL = "AUTH_FAIL"
PASS_MISSING = "PASS_MISSING"
PASS_EXPIRED = "PASS_EXPIRED"
NONCE_REPLAY = "NONCE_REPLAY"
SCOPE_FAIL = "SCOPE_FAIL"

REQUIRED_ENVELOPE_FIELDS = [
    "pass_id",
    "controller_id",
    "scope",
    "issued_at_ms",
    "expires_at_ms",
    "nonce",
    "alg_id",
    "constraints_profile",
    "cmd",
]

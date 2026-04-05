REQUIRED_SCOPE = "CMD_VEL"
DEFAULT_TTL_MS = 800

# Gate outcomes
ALLOW = "ALLOW"
CLAMP = "CLAMP"
HOLD_LAST_SAFE = "HOLD_LAST_SAFE"
SAFE_STOP = "SAFE_STOP"

# Authority failures
AUTH_FAIL = "AUTH_FAIL"
PASS_MISSING = "PASS_MISSING"
PASS_EXPIRED = "PASS_EXPIRED"
NONCE_REPLAY = "NONCE_REPLAY"
SCOPE_FAIL = "SCOPE_FAIL"

# Physical safety failures
INV1_VIOLATED = "INV1_VIOLATED"   # bounded linear speed
INV2_VIOLATED = "INV2_VIOLATED"   # bounded angular speed
INV3_VIOLATED = "INV3_VIOLATED"   # bounded actuation change rate
ROLLING_MEAN_EXCEEDED = "ROLLING_MEAN_EXCEEDED"

# Physical safety bounds
V_MAX = 0.22          # m/s
W_MAX = 2.84          # rad/s
A_V_MAX = 0.50        # m/s^2
A_W_MAX = 2.50        # rad/s^2

# Rolling mean configuration
ROLLING_MEAN_WINDOW = 5
ROLLING_MEAN_THETA_V = 0.08
ROLLING_MEAN_THETA_W = 0.60

# Timing fallback for rate checks
DEFAULT_DT = 0.10
MIN_DT = 1e-3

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

MSG_AGE_EXCEEDED = "MSG_AGE_EXCEEDED"
TIMING_INCOHERENT = "TIMING_INCOHERENT"

AGE_MAX_SEC = 0.20
DELAY_ATTACK_SEC_DEFAULT = 0.35
BACKWARD_STAMP_SEC_DEFAULT = 1.00
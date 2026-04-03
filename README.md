# AegisCore InvariantNet

Trust-anchored actuator-boundary integrity for ROS 2 robots.

AegisCore InvariantNet is a ROS 2 safety and security proof-of-concept that places a gate at the actuator boundary so valid middleware traffic is not automatically trusted as safe motion. The Stage 0 PoC demonstrates that only the AegisCore Gate publishes the final actuator command, while spoofed unsafe commands are converted into `SAFE_STOP` before reaching the driver-side interface.

## Stage 0 Goal

Stage 0 establishes the minimum end-to-end PoC spine:

- normal controller publishes candidate motion commands
- attacker publishes spoofed candidate motion commands
- AegisCore Gate is the only node that publishes final safe actuator commands
- safe commands are forwarded to the driver-side receiver
- gate decisions are logged for evidence
- unsafe spoofed commands trigger `SAFE_STOP`

## Current Stage 0 Behavior

The current gate applies simple placeholder invariant checks:

- `max_linear_x = 0.50`
- `max_angular_z = 0.50`

Expected behavior:

- normal controller command `v = 0.20`, `w = 0.10` becomes `ALLOW`
- spoofed attacker command `v = 1.50`, `w = 1.20` becomes `SAFE_STOP`
- on `SAFE_STOP`, the gate publishes zeroed safe output:
  - `safe_v = 0.00`
  - `safe_w = 0.00`

## Package Structure

```text
aegiscore_stage0/
├── aegiscore_stage0/
│   ├── aegis_gate_node.py
│   ├── attacker_node.py
│   ├── constants.py
│   ├── controller_node.py
│   ├── driver_proxy_node.py
│   └── logger_node.py
├── config/
│   └── stage0_config.yaml
├── launch/
│   └── stage0.launch.py
├── package.xml
├── setup.cfg
└── setup.py

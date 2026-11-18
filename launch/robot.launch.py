#!/usr/bin/env python3
# robot.launch.py — dome_telemetry's battery telemetry node on the physical robot
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-11-18
# Updated: 2026-11-18
# Open Source Under MIT license
#
# Usage:
#   bl dome_telemetry robot.launch.py            # this package alone
#   bl dome2 robot.launch.py --options "d b"     # via dome2's "battery" subsystem
"""Start the battery telemetry node.

Starts `battery_telemetry_node`, which reads the INA219 UPS and publishes
`/telemetry/battery` (every 0.5 s by default). With no UPS it stays up and
publishes nothing. Per stack/launch_conventions.md this file starts only
dome_telemetry's own node; dome2 combines it with other packages.
"""

from better_launch import BetterLaunch, launch_this


@launch_this(ui=True)
def robot_launch():
    """Start battery_telemetry_node as `battery_telemetry`. Takes no arguments."""
    bl = BetterLaunch()
    bl.node("dome_telemetry", "battery_telemetry_node", "battery_telemetry")

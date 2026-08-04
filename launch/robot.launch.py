#!/usr/bin/env python3
# robot.launch.py — battery telemetry node, launched with hardware driver bringup
# Author: Pito Salas and Claude Code
# Open Source Under MIT license
from better_launch import BetterLaunch, launch_this


@launch_this(ui=True)
def robot_launch():
    bl = BetterLaunch()
    bl.node("dome_telemetry", "battery_telemetry_node", "battery_telemetry")

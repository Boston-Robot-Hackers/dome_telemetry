"""
conftest.py — shared test fixtures and fake ROS2 module injection.

Injects minimal fake ROS2/message modules so tests can import dome_telemetry
modules without a ROS2 installation. Must run before any test module imports
that trigger rclpy or dome_telemetry_msgs.
"""

import sys
from types import ModuleType
from unittest.mock import Mock


def _inject_fake_ros2():
    if "rclpy" in sys.modules:
        return

    def _declare_parameter(self, name, default_value):
        if not hasattr(self, "_fake_params"):
            self._fake_params = {}
        self._fake_params[name] = default_value

    def _get_parameter(self, name):
        return Mock(value=self._fake_params[name])

    fake_node_class = type(
        "Node",
        (),
        {
            "__init__": lambda self, name: None,
            "create_publisher": lambda *a, **kw: Mock(),
            "create_timer": lambda *a, **kw: Mock(),
            "get_logger": lambda self: Mock(),
            "get_clock": lambda self: Mock(),
            "declare_parameter": _declare_parameter,
            "get_parameter": _get_parameter,
        },
    )

    fake_rclpy = ModuleType("rclpy")
    fake_rclpy.init = Mock()
    fake_rclpy.spin = Mock()
    fake_rclpy.shutdown = Mock()
    fake_rclpy.ok = Mock(return_value=True)

    fake_executors_mod = ModuleType("rclpy.executors")
    fake_executors_mod.ExternalShutdownException = type(
        "ExternalShutdownException", (Exception,), {}
    )

    fake_node_mod = ModuleType("rclpy.node")
    fake_node_mod.Node = fake_node_class

    sys.modules.setdefault("rclpy", fake_rclpy)
    sys.modules.setdefault("rclpy.node", fake_node_mod)
    sys.modules.setdefault("rclpy.executors", fake_executors_mod)


def _inject_fake_battery_stats_msg():
    if "dome_telemetry_msgs.msg" in sys.modules:
        return

    class FakeHeader:
        def __init__(self):
            self.stamp = None

    class BatteryStats:
        def __init__(self):
            self.header = FakeHeader()
            self.bus_voltage_v = 0.0
            self.current_a = 0.0
            self.power_w = 0.0
            self.percent = 0.0
            self.ext5v_v = 0.0
            self.is_undervoltage_now = False

    fake_pkg = ModuleType("dome_telemetry_msgs")
    fake_msg_mod = ModuleType("dome_telemetry_msgs.msg")
    fake_msg_mod.BatteryStats = BatteryStats
    fake_pkg.msg = fake_msg_mod
    sys.modules.setdefault("dome_telemetry_msgs", fake_pkg)
    sys.modules.setdefault("dome_telemetry_msgs.msg", fake_msg_mod)


_inject_fake_ros2()
_inject_fake_battery_stats_msg()

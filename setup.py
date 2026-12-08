import os
from glob import glob

from setuptools import find_packages, setup

package_name = "dome_telemetry"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        (
            os.path.join("share", package_name, "launch"),
            glob(os.path.join("launch", "*.launch.py")),
        ),
    ],
    install_requires=["setuptools"],
    # colcon test runs pytest only if it is declared here.
    extras_require={"test": ["pytest"]},
    zip_safe=True,
    maintainer="pitosalas",
    maintainer_email="pitosalas@gmail.com",
    description="Telemetry for the DOME stack: battery node, shared library, analyzer.",
    license="MIT",
    entry_points={
        "console_scripts": [
            "battery_telemetry_node = dome_telemetry.nodes.battery_telemetry_node:main",
        ],
    },
)

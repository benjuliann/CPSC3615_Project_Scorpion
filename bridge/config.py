"""config.py - Bridge settings. Defaults; see docs/protocol.md."""

import glob
import sys

# Windows: COMx. macOS: the ESP32's USB-serial chip shows up as /dev/cu.usbserial-* (CP210x/CH340).
if sys.platform == "darwin":
    _ports = sorted(glob.glob("/dev/cu.usbserial-*") + glob.glob("/dev/cu.SLAB_USBtoUART*")
                    + glob.glob("/dev/cu.wchusbserial*"))
    SERIAL_PORT = _ports[0] if _ports else "/dev/cu.usbserial-0001"
else:
    SERIAL_PORT = "COM3"  # TODO set per machine
BAUD = 115200
MARS_JAR = "tools/Mars.jar"  # TODO
MIPS_FILES = ["mips/scorpion.asm", "mips/joints.asm", "mips/pwm.asm"]  # assembled together
FAILSAFE_MS = 2000
KEY_REPEAT_DELAY_MS = 250  # hold a key this long before it starts repeating
KEY_REPEAT_INTERVAL_MS = 60  # then one 5-degree step per interval
NUM_JOINTS = 6  # 0 base, 1 shoulder, 2 elbow, 3 wrist pitch, 4 wrist roll, 5 gripper
CONTROLLER_MAP = {}  # TODO button/axis -> joint/direction (main input)
KEY_MAP = {}  # TODO key -> joint/direction (backup input)

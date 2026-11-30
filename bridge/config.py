"""config.py - Bridge settings. Defaults; see docs/protocol.md."""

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

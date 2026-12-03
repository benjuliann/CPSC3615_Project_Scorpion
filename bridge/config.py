"""config.py - Bridge settings. Defaults; see docs/protocol.md."""

import glob
import sys

import pygame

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
KEY_REPEAT_DELAY_MS = 250  # hold a key this long before it starts repeating
KEY_REPEAT_INTERVAL_MS = 60  # then one 5-degree step per interval
NUM_JOINTS = 6  # 0 base, 1 shoulder, 2 elbow, 3 wrist pitch, 4 wrist roll, 5 gripper

# --- Xbox controller (main input) ---------------------------------------------
# The controller sends the same keys as the keyboard (+ key / - key per joint:
# q/a base, w/s shoulder, e/d elbow, r/f wrist pitch, t/g wrist roll, y/h gripper).
# Swap the two keys of a joint if it moves the wrong way.
# Held inputs repeat with the KEY_REPEAT_* timing above.
CONTROLLER_DEADZONE = 0.5  # stick/trigger must pass this fraction of full travel
CONTROLLER_AXES = {  # (axis, direction) -> key, repeats while held
    (pygame.CONTROLLER_AXIS_LEFTX, +1): "a",  # left stick right -> base -
    (pygame.CONTROLLER_AXIS_LEFTX, -1): "q",  # left stick left  -> base +
    (pygame.CONTROLLER_AXIS_LEFTY, -1): "s",  # left stick up    -> shoulder - (stick up is negative)
    (pygame.CONTROLLER_AXIS_LEFTY, +1): "w",  # left stick down  -> shoulder +
    (pygame.CONTROLLER_AXIS_RIGHTY, -1): "e",  # right stick up   -> elbow +
    (pygame.CONTROLLER_AXIS_RIGHTY, +1): "d",  # right stick down -> elbow -
    (pygame.CONTROLLER_AXIS_TRIGGERLEFT, +1): "r",  # LT -> wrist pitch +
    (pygame.CONTROLLER_AXIS_TRIGGERRIGHT, +1): "t",  # RT -> wrist roll +
}
CONTROLLER_HOLD_BUTTONS = {  # button -> key, repeats while held
    pygame.CONTROLLER_BUTTON_LEFTSHOULDER: "f",  # LB -> wrist pitch -
    pygame.CONTROLLER_BUTTON_RIGHTSHOULDER: "g",  # RB -> wrist roll -
    pygame.CONTROLLER_BUTTON_A: "h",  # A -> gripper open (lower pulse = open)
    pygame.CONTROLLER_BUTTON_B: "y",  # B -> gripper close
}
CONTROLLER_QUIT_BUTTON = pygame.CONTROLLER_BUTTON_X
CONTROLLER_RESET_BUTTON = pygame.CONTROLLER_BUTTON_Y  # HOME the arm, keep running
KEY_MAP = {}  # TODO key -> joint/direction (backup input)

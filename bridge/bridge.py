"""bridge.py - The Scorpion: keyboard -> MARS -> ESP32 bridge.

Owner: Bridge team
Run:   python bridge/bridge.py   (from repo root)

Responsibilities:
- Launch MARS headless: java -jar tools/Mars.jar nc sm <config.MIPS_FILES>
- Read the controller (keyboard as backup) and feed input to MARS stdin
- Read OK / ERR replies from the ESP32
- Read command lines from MARS stdout
- Validate each line against docs/protocol.md
- Forward valid lines to the ESP32 over USB serial (115200 baud)
- Handle shutdown cleanly (stop MARS, close serial)
"""

# TODO: imports (subprocess, serial, pygame for controller/keyboard, config)

import queue
import subprocess
import threading
import serial
import pygame
import config

pulse_min = 500 # 0 degrees (lowest arm can go)
pulse_max = 2500 # 180 degrees (Highest point the arm can extend)

controller_axes = {
    0: (0, 1),  # left stick X  -> base
    1: (1, -1), # left stick Y  -> shoulder (up is negative on most pads)
    2: (3, 1),  # right stick Y -> elbow
    3: (2, -1), # right stick X -> wrist pitch
}

controller_buttons = {
    0: (5, +1), 1: (5, -1),   # A / B   -> gripper
    4: (4, -1), 5: (4, +1),   # bumpers -> wrist roll)
}

# --- MARS launch and pipes ---------------------------------------------------
# MARS "nc" mode reads stdin one LINE per read_char and keeps only its first
# char, so every key goes on its own line. An empty line or a closed stdin
# crashes MARS; "x" makes the program exit cleanly. Run from the repo root.

def start_mars():
    """Launch MARS headless on the MIPS program. Returns the Popen process."""
    return subprocess.Popen(
        ["java", "-jar", config.MARS_JAR, "nc", "sm", *config.MIPS_FILES],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)


def read_mars_output(mars, lines):
    """Thread: put each non-blank MARS stdout line in `lines`; None when MARS exits."""
    for line in mars.stdout:
        line = line.strip()
        if line:                    # MARS prints a blank line on exit
            lines.put(line)
    lines.put(None)


def send_key(mars, key):
    """Send one key to MARS, on its own line."""
    if len(key) != 1:
        raise ValueError(f"send_key needs exactly one char, got {key!r}")
    mars.stdin.write(key + "\n")
    mars.stdin.flush()


def stop_mars(mars):
    """Ask the MIPS program to quit ('x'); kill MARS if it doesn't exit."""
    try:
        send_key(mars, "x")
    except OSError:                 # MARS already gone (pipe closed)
        pass
    try:
        mars.wait(timeout=5)
    except subprocess.TimeoutExpired:
        mars.kill()


def main():
    mars = start_mars()
    lines = queue.Queue()           # command lines from MARS, e.g. "J0:1555"
    threading.Thread(target=read_mars_output, args=(mars, lines), daemon=True).start()
    try:
        # TODO: open serial port
        # TODO: main loop: read controller/keys -> send_key(mars, k),
        #       lines.get_nowait() -> validate -> serial
        pass
    finally:
        stop_mars(mars)


if __name__ == "__main__":
    main()

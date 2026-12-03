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
import re
import subprocess
import threading
import time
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


# --- Serial / ESP32 ------------------------------------------------------------

JOINT_KEYS = "qwertyasdfgh"         # keys the MIPS program understands (x = quit)


def valid_line(line):
    """True if line is J<0-5>:<pulse_min-pulse_max> (docs/protocol.md)."""
    m = re.fullmatch(r"J([0-5]):(\d+)", line)
    return bool(m) and pulse_min <= int(m.group(2)) <= pulse_max


def open_serial():
    """Open the ESP32 port without resetting the board, and wait until it answers PING.

    DTR/RTS are wired to the ESP32's reset pin. Keeping them off on open means
    neither opening nor closing the port reboots it, so the servos never go limp.
    """
    esp = serial.Serial(timeout=1)
    esp.port = config.SERIAL_PORT
    esp.baudrate = config.BAUD
    esp.dtr = False
    esp.rts = False
    esp.open()
    deadline = time.time() + 5      # in case the board is still booting
    while time.time() < deadline:
        esp.write(b"PING\n")
        if esp.readline().decode(errors="replace").strip() == "OK":
            break
    esp.reset_input_buffer()        # drop any extra OK / "Ready." lines
    return esp


def forward(esp, line):
    """Send one command line to the ESP32 and print its reply."""
    esp.write((line + "\n").encode())
    reply = esp.readline().decode(errors="replace").strip()
    print(f"{line} -> {reply or '(no reply)'}")


def home(esp):
    """Send HOME and wait while the ESP32 slowly moves the arm to its start position."""
    print("Homing...")
    esp.timeout = 30                # worst case ~12 s (6 joints x 2000 us at 1000 us/s)
    forward(esp, "HOME")
    esp.timeout = 1


def main():
    esp = open_serial()
    home(esp)                       # no reset any more, so sync the arm with MIPS's start angles
    mars = start_mars()
    lines = queue.Queue()           # command lines from MARS, e.g. "J0:1555"
    threading.Thread(target=read_mars_output, args=(mars, lines), daemon=True).start()

    pygame.init()
    pygame.display.set_mode((320, 120))
    pygame.display.set_caption("Scorpion - focus here, x/Esc quits")
    pygame.key.set_repeat(config.KEY_REPEAT_DELAY_MS, config.KEY_REPEAT_INTERVAL_MS)
    clock = pygame.time.Clock()
    try:
        running = True
        while running:
            # TODO: controller input (main); keyboard is the backup
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE or event.unicode == "x":
                        running = False
                    elif event.unicode and event.unicode in JOINT_KEYS:
                        send_key(mars, event.unicode)

            while True:
                try:
                    line = lines.get_nowait()
                except queue.Empty:
                    break
                if line is None:            # MARS exited
                    running = False
                elif valid_line(line):
                    forward(esp, line)
                else:
                    print(f"dropped bad line from MARS: {line!r}")
            clock.tick(60)
    finally:
        stop_mars(mars)
        home(esp)
        esp.close()
        pygame.quit()


if __name__ == "__main__":
    main()

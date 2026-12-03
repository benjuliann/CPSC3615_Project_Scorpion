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

import os
import queue
import re
import subprocess
import threading
import time
import serial
import pygame
from pygame._sdl2 import controller
import config

pulse_min = 500 # 0 degrees (lowest arm can go)
pulse_max = 2500 # 180 degrees (Highest point the arm can extend)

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


# --- Xbox controller (main input) --------------------------------------------------
# Uses SDL's GameController API so A/B/LB/LT... mean the same on every driver.

def controller_held_keys(pad):
    """Keys for every stick/trigger/button currently held on the controller."""
    threshold = config.CONTROLLER_DEADZONE * 32767   # axes read -32768..32767
    keys = [key for (axis, sign), key in config.CONTROLLER_AXES.items()
            if pad.get_axis(axis) * sign > threshold]
    keys += [key for button, key in config.CONTROLLER_HOLD_BUTTONS.items()
             if pad.get_button(button)]
    return keys


def keyboard_held():
    """True while any joint key is held on the keyboard (keyboard overrides the controller)."""
    pressed = pygame.key.get_pressed()
    return any(pressed[pygame.key.key_code(k)] for k in JOINT_KEYS)


def home(esp):
    """Send HOME and wait while the ESP32 slowly moves the arm to its start position."""
    print("Homing...")
    esp.timeout = 30                # worst case ~12 s (6 joints x 2000 us at 1000 us/s)
    waiter = threading.Thread(target=forward, args=(esp, "HOME"))
    waiter.start()
    while waiter.is_alive():        # keep the window responding, or Windows freezes it
        if pygame.display.get_init():
            pygame.event.pump()
        waiter.join(0.05)
    esp.timeout = 1


def launch_mars():
    """Start MARS and its stdout reader. Returns (mars, queue of command lines e.g. "J0:1555")."""
    mars = start_mars()
    lines = queue.Queue()
    threading.Thread(target=read_mars_output, args=(mars, lines), daemon=True).start()
    return mars, lines


def reset(mars, esp):
    """HOME the arm and restart MARS so its joint angles match again. Returns launch_mars()."""
    stop_mars(mars)
    home(esp)
    pygame.event.clear()            # drop keys/buttons pressed while homing
    return launch_mars()


def main():
    esp = open_serial()
    home(esp)                       # no reset any more, so sync the arm with MIPS's start angles
    mars, lines = launch_mars()

    os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"   # controller works without window focus
    pygame.init()
    controller.init()
    pygame.display.set_mode((320, 120))
    pygame.display.set_caption("Scorpion - focus here, x/Esc quits")
    pygame.key.set_repeat(config.KEY_REPEAT_DELAY_MS, config.KEY_REPEAT_INTERVAL_MS)
    clock = pygame.time.Clock()
    pad = None                      # Xbox controller, once one is plugged in
    next_send = {}                  # held controller key -> time (ms) of its next repeat
    try:
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE or event.unicode == "x":
                        running = False
                    elif event.unicode == "z":
                        mars, lines = reset(mars, esp)
                    elif event.unicode and event.unicode in JOINT_KEYS:
                        send_key(mars, event.unicode)
                elif event.type == pygame.CONTROLLERDEVICEADDED and pad is None:
                    pad = controller.Controller(event.device_index)
                    print(f"controller connected: {pad.name}")
                elif event.type == pygame.CONTROLLERDEVICEREMOVED and pad and not pad.attached():
                    print("controller disconnected")
                    pad = None
                elif event.type == pygame.CONTROLLERBUTTONDOWN:
                    if event.button == config.CONTROLLER_QUIT_BUTTON:
                        running = False
                    elif event.button == config.CONTROLLER_RESET_BUTTON:
                        mars, lines = reset(mars, esp)

            # Controller: first step at once, then repeat like a held key.
            held = controller_held_keys(pad) if pad and not keyboard_held() else []
            next_send = {k: t for k, t in next_send.items() if k in held}
            now = pygame.time.get_ticks()
            for key in held:
                if key not in next_send:
                    send_key(mars, key)
                    next_send[key] = now + config.KEY_REPEAT_DELAY_MS
                elif now >= next_send[key]:
                    send_key(mars, key)
                    next_send[key] = now + config.KEY_REPEAT_INTERVAL_MS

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

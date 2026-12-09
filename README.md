# The Scorpion: a MIPS-controlled robot arm

A 6-joint robot arm whose control logic is written in **MIPS assembly** and runs in the **MARS** simulator. A Python bridge feeds controller/keyboard input into MARS and forwards the command lines MARS prints to an **ESP32**, which drives the servos.

```
Xbox controller / keyboard -> bridge/bridge.py -> (stdin) MARS running mips/scorpion.asm
    -> (stdout command lines, e.g. "J0:1555") -> bridge.py -> (USB serial, 115200) -> ESP32 -> servo PWM (50 Hz)
```

- **MIPS** (`mips/`) owns the joint table, input handling, limit clamping, the angle-to-pulse conversion and formatting the command lines.
- **The bridge** (`bridge/`) launches MARS headless, reads the controller and keyboard (pygame), checks each MARS line, forwards it to the ESP32 and prints the reply.
- **The ESP32 firmware** (`firmware/`, C++/Arduino, not MIPS) parses each line and drives the servos.
- The main program was written first in C (`reference/`) and then translated **by hand** into MIPS. The MIPS is not compiler output.

## Repo layout

```
scorpion-mips-arm/
├── mips/                    # the real program, runs in MARS
│   ├── scorpion.asm         # main: joint table, input loop, output
│   ├── joints.asm           # joint accessors + clamp
│   ├── pwm.asm              # angle -> pulse width
│   └── tests/test_pwm.asm
├── reference/               # C version, hand-translated into mips/
│   ├── scorpion.c  joints.c  pwm.c
│   └── tests/test_reference.c
├── bridge/                  # Python: controller/keyboard -> MARS -> ESP32
│   ├── bridge.py
│   ├── config.py            # serial port, controller mapping, key repeat
│   └── requirements.txt
├── firmware/scorpion_esp32/ # ESP32 sketch (PlatformIO or Arduino IDE)
│   ├── scorpion_esp32.ino
│   ├── config.h             # pins, pulse limits, HOME speed
│   └── platformio.ini
├── UI/scorpion_ui.py        # optional standalone UI (see below)
└── tools/Mars.jar           # MARS 4.5
```

## Hardware

| Part | Notes |
|------|-------|
| diymore ROT3U 6DOF aluminium arm kit | 6 joints |
| 6 × MG996 servos | one per joint |
| ESP32 dev board (`esp32dev`) | ours uses a Silicon Labs CP210x USB-serial chip |
| 5–6 V servo power supply, around 10 A | servos are **not** powered from the ESP32 or USB |
| USB data cable | many USB-C cables only carry power |
| Xbox controller (optional) | keyboard works as a backup |

### Wiring

| Joint | ESP32 GPIO |
|-------|------------|
| 0 base | 13 |
| 1 shoulder | 14 |
| 2 elbow | 27 |
| 3 wrist pitch | 26 |
| 4 wrist roll | 25 |
| 5 gripper | 33 |

Pins are set in `firmware/scorpion_esp32/config.h`.

- Connect the servo supply ground to the ESP32 ground.
- Don't use GPIO 34–39 (input only) or the boot strapping pins (0, 2, 12, 15) for servos.
- Keep hands clear on first power-up: the servos jump to their start positions.

## Setup

Run all commands from the repo root.

### 1. Requirements

| Tool | Used for |
|------|----------|
| Java 8+ | Running MARS (`tools/Mars.jar` is already in the repo) |
| Python 3.10–3.13 | The bridge (`pygame` may not install on newer Python) |
| VS Code + PlatformIO, or Arduino IDE 2 | Uploading the firmware |
| USB-serial driver (CP210x, or CH340 on some boards) | Talking to the ESP32 |
| gcc (optional) | Running the C reference tests |

Check that MARS works: `java -jar tools/Mars.jar nc sm mips/tests/test_pwm.asm mips/pwm.asm` should print three `PASS` lines.

### 2. Python

```
python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux
pip install -r bridge/requirements.txt
```

This installs `pyserial` (ESP32) and `pygame` (controller and keyboard).

### 3. ESP32 firmware

Plug in the ESP32 and find its serial port:
- Windows: **Device Manager > Ports (COM & LPT)** shows *Silicon Labs CP210x USB to UART Bridge (COMx)*. If it has a ⚠ icon, install the **CP210x Universal Windows Driver** from silabs.com.
- macOS / Linux: something like `/dev/cu.usbserial-0001` or `/dev/ttyUSB0`.
- Any OS, after step 2: `python -m serial.tools.list_ports -v`.

**PlatformIO (recommended):** in VS Code install the PlatformIO IDE extension, **File > Open Folder** `firmware/scorpion_esp32` (not the repo root), then click **Upload** (→) in the status bar. The first build downloads the ESP32 platform and `ESP32Servo` (several hundred MB, about 5 minutes).

**Arduino IDE 2:** add `https://espressif.github.io/arduino-esp32/package_esp32_index.json` under **File > Preferences > Additional boards manager URLs**, install **esp32 by Espressif Systems** and the **ESP32Servo** library, open `scorpion_esp32.ino`, pick **ESP32 Dev Module** and your port, then **Upload**.

Upload problems:
- Stuck on `Connecting....`: hold the **BOOT** button until writing starts.
- `could not open port` / `Access is denied`: another program (serial monitor, the bridge) has the port open.
- `MissingPackageManifestError`: an earlier PlatformIO download was cut off. Delete the half-installed package in `~/.platformio/packages` and upload again.

Check the board in a serial monitor at 115200 baud. After a reset it prints `Ready.` (about 2 s), then:

| Send | Expected |
|------|----------|
| `PING` | `OK` |
| `J0:1600` | base moves slightly, `OK` |
| `J0:1500` | base moves back, `OK` |

**Close the serial monitor before starting the bridge.** Only one program can use the port at a time.

### 4. Point the bridge at the ESP32

Set `SERIAL_PORT` in `bridge/config.py` to your port (e.g. `"COM3"` or `"/dev/cu.usbserial-0001"`).

## Running

With the servo supply on, the ESP32 plugged in and the serial monitor closed:

```
python bridge/bridge.py
```

1. The bridge opens the port (without resetting the ESP32), waits for `PING` → `OK`, sends `HOME` (the arm slowly moves to its start position, claw first), then starts MARS (about 1 s).
2. A small pygame window opens. For the keyboard, **click it**: keys only register while it has focus. The controller works without focus; plugging it in prints `controller connected: ...`.
3. Each move prints the command and the ESP32's reply, e.g. `J0:1555 -> OK`.
4. To quit: `x`, `Esc`, the controller's **X**, or close the window. The bridge stops MARS, sends `HOME` and closes the port.

### Controls

Each step moves a joint 5°. Holding an input repeats it (250 ms delay, then every 60 ms; `KEY_REPEAT_*` in `bridge/config.py`). Joints stop at their limits.

| Controller | Key | Joint | Direction |
|------------|-----|-------|-----------|
| Left stick left / right | `q` / `a` | base | + / − |
| Left stick down / up | `w` / `s` | shoulder | + / − |
| Right stick up / down | `e` / `d` | elbow | + / − |
| LT / LB | `r` / `f` | wrist pitch | + / − |
| RT / RB | `t` / `g` | wrist roll | + / − |
| B / A | `y` / `h` | gripper | close / open |
| Y | `z` | all | reset: slowly return to the start position (keeps running) |
| X | `x` / `Esc` | — | quit |

- Wrist pitch starts at its upper limit, so `r` does nothing until you press `f`.
- While a joint key is held on the keyboard, the controller is ignored.
- During a reset the arm homes and MARS restarts; inputs pressed meanwhile are ignored.
- If a joint moves the wrong way on the controller, swap its two keys in `CONTROLLER_*` in `bridge/config.py`.

### Troubleshooting

| Problem | Fix |
|---------|-----|
| Every line ends in `(no reply)` | Wrong `SERIAL_PORT`, or the firmware isn't uploaded |
| `could not open port` | The serial monitor or another program has the port open |
| Servos jitter, or the ESP32 resets when moving | Servo supply too weak, or its ground isn't connected to the ESP32 |
| No `controller connected` line | Replug the controller or restart the bridge (on Windows check it shows in `joy.cpl`); the keyboard still works |

### Running MARS by itself

```
java -jar tools/Mars.jar nc sm mips/scorpion.asm mips/joints.asm mips/pwm.asm
```

Type one key per line (e.g. `q` then Enter); it prints the command line, e.g. `J0:1555`. Quit with `x`. MARS's `nc` mode reads a whole line per key and keeps the first character; an empty line or closed input crashes it.

On Windows, don't pipe keys into MARS from PowerShell 5.1: it adds a byte-order mark and the first key is lost. Use Git Bash (`printf 'q\nx\n' | java -jar ...`) or type them.

## Serial protocol

USB serial, 115200 baud, 8N1, ASCII, one command per line ending in `\n`.

| Command | Meaning | Reply |
|---------|---------|-------|
| `J<id>:<pulse_us>` | Set joint `<id>` (0–5) to a pulse width in µs, e.g. `J1:1500` | `OK` |
| `HOME` | Move all joints slowly to their start positions, one at a time from the gripper (J5) to the base (J0) | `OK` when done |
| `PING` | Status check | `OK` |

The ESP32 replies with one line per command. A rejected command gets one of these messages instead of `OK`:

| Reply | When |
|-------|------|
| `The format must be J(joint number):(500 <= value <= 2500)` | Not a known command |
| `The joint value isn't 0-5` | Joint ID out of range |
| `The value is out of range` | Pulse outside that joint's limits in `config.h` |

| Joint ID | 0 | 1 | 2 | 3 | 4 | 5 |
|----------|---|---|---|---|---|---|
| Joint | base | shoulder | elbow | wrist pitch | wrist roll | gripper |

### Angles and pulses

MIPS converts each angle (0–180°) with integer math (`mips/pwm.asm`):

```
pulse_us = 500 + (angle * 2000) / 180        0° -> 500, 90° -> 1500, 180° -> 2500
```

The per-joint angle limits and start angles are in the joint table at the top of `mips/scorpion.asm` (and `reference/scorpion.c`). The firmware accepts 500–2500 µs on every joint (`config.h`); the bridge also drops any MARS line that isn't `J0`–`J5` with a pulse in 500–2500.

| Joint | Start | Min | Max |
|-------|-------|-----|-----|
| base | 90° | 5° | 175° |
| shoulder | 144° | 0° | 180° |
| elbow | 36° | 0° | 180° |
| wrist pitch | 90° | 0° | 90° |
| wrist roll | 90° | 0° | 180° |
| gripper | 18° | 0° | 63° |

The start angles match `START_US` in `scorpion_esp32.ino` (what `HOME` returns to). Change them together.

## Tests

```
# MIPS angle -> pulse (prints three PASS lines)
java -jar tools/Mars.jar nc sm mips/tests/test_pwm.asm mips/pwm.asm

# C reference (exit code 0 = all passed)
gcc reference/tests/test_reference.c reference/joints.c reference/pwm.c -o test_reference
./test_reference
```

## Optional: standalone UI

`UI/scorpion_ui.py` is a pygame window that shows the joints and the controller. It **does not use MARS**: it repeats the joint logic in Python, so it is not part of the MIPS pipeline above.

```
python UI/scorpion_ui.py                 # print command lines only
python UI/scorpion_ui.py --port COM3     # also send them to the ESP32
```

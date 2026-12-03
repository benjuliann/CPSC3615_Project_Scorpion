# Quick Setup

Get a Windows laptop ready to run The Scorpion. Run all commands from the repo root.

## What you need

| Tool | Used for | Needed by |
|------|----------|-----------|
| Git | Cloning the repo | Everyone |
| Java (JRE/JDK 8+) | Running MARS | Everyone |
| MARS 4.5 (`tools/Mars.jar`, already in the repo) | Running the MIPS program | Everyone |
| Python 3.10+ (tested on 3.10; if `pip install pygame` fails on a very new Python, use 3.10–3.13) | Bridge and test tools | Everyone |
| VS Code + PlatformIO (or Arduino IDE 2) | Uploading firmware | Whoever flashes the ESP32 |
| USB-serial driver (our board: Silicon Labs CP210x) | Talking to the ESP32 | Whoever plugs in the ESP32 |
| A USB cable that carries data (not charge-only) | Connecting the ESP32 | Whoever plugs in the ESP32 |
| C compiler, e.g. gcc (optional) | Building and testing `reference/*.c` | Whoever writes the C reference |

Check what you already have:

```
git --version
java -version
python --version
```

## 1. Clone the repo

```
git clone <repo-url>
cd scorpion-mips-arm
```

## 2. MARS

1. MARS 4.5 is committed at `tools/Mars.jar`. This is the path `bridge/config.py` expects. Nothing to download.
2. Test it: `java -jar tools/Mars.jar nc sm mips/tests/test_pwm.asm mips/pwm.asm`. It should print three `PASS` lines and exit.

## 3. Python

```
python -m venv .venv
.venv\Scripts\activate
pip install -r bridge/requirements.txt
```

This installs `pyserial` (talks to the ESP32) and `pygame` (reads the controller and the keyboard).

- Activate the venv (`.venv\Scripts\activate`) every time you open a new terminal.
- Don't commit `.venv/`.

## 4. ESP32 firmware

### Driver and COM port

Plug in the ESP32. In **Device Manager > Ports (COM & LPT)**, it should show as **Silicon Labs CP210x USB to UART Bridge (COMx)**. Note the COM number.

- If it shows as **CP2102 USB to UART Bridge Controller** with a ⚠ icon (or under *Other devices*), the driver is missing:
  1. Right-click it > **Update driver** > **Search automatically for drivers**.
  2. If that finds nothing, download the **CP210x Universal Windows Driver** from silabs.com ("CP210x VCP drivers"). Unzip it, right-click `silabser.inf` > **Install**, then replug the board.
- If nothing appears at all, try another USB cable; many USB-C cables only carry power.
- If your board has a CH340 chip instead, install the CH340 driver.
- Check from a terminal: `python -m serial.tools.list_ports -v` (after step 3).

### Option A: PlatformIO (recommended)

The firmware folder is a PlatformIO project (`firmware/scorpion_esp32/platformio.ini`, board `esp32dev`). PlatformIO installs the ESP32 platform and the `ESP32Servo` library on the first build. **The first build downloads several hundred MB and can take about 5 minutes**; later builds are quick.

From VS Code:

1. Install **VS Code**, then the **PlatformIO IDE** extension (VS Code suggests it when you open the folder).
2. **File > Open Folder**, pick `firmware/scorpion_esp32` (not the repo root).
3. Click **Upload** (→) in the bottom status bar. PlatformIO picks the COM port automatically; if it picks the wrong one, set `upload_port` in `platformio.ini` locally and don't commit it.
4. **Serial Monitor** (plug icon) opens at 115200 baud. Type a command (e.g. `PING`) and press Enter.

Or from a terminal, from the repo root (the PlatformIO extension installs `pio.exe` here; replace `COM3` with your port):

```
# PowerShell
& "$env:USERPROFILE\.platformio\penv\Scripts\pio.exe" run -d firmware/scorpion_esp32 -t upload --upload-port COM3
& "$env:USERPROFILE\.platformio\penv\Scripts\pio.exe" device monitor -d firmware/scorpion_esp32 --port COM3

# Git Bash
~/.platformio/penv/Scripts/pio.exe run -d firmware/scorpion_esp32 -t upload --upload-port COM3
~/.platformio/penv/Scripts/pio.exe device monitor -d firmware/scorpion_esp32 --port COM3
```

Upload problems:

- **`MissingPackageManifestError`**: an earlier download was interrupted. Delete the half-installed package in `%USERPROFILE%\.platformio\packages` (for us it was `framework-arduinoespressif32`) and upload again; PlatformIO downloads it again.
- **Stuck on `Connecting....`**: hold the **BOOT** button on the board until writing starts.
- **`could not open port` / `Access is denied`**: another program (serial monitor, Arduino IDE, the bridge) has the port open. Close it.

### Check the board

Open the serial monitor (115200 baud). After a reset it prints boot messages, then `Ready.` once all six servos are attached (about 2 s). Then type:

| Send | Expected |
|------|----------|
| `PING` | `OK` |
| `J0:1600` | Base moves slightly, `OK` |
| `J0:1500` | Base moves back, `OK` |
| `J5:1300` | Out-of-range message (gripper max is 1200); nothing moves |

**Close the monitor (Ctrl+C) before starting the bridge.** Only one program can use the COM port at a time.

### Option B: Arduino IDE 2

1. Install **Arduino IDE 2**.
2. **File > Preferences > Additional boards manager URLs**, add:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
3. **Tools > Board > Boards Manager**, install **esp32 by Espressif Systems**.
4. **Sketch > Include Library > Manage Libraries**, install **ESP32Servo** (unless the team decides to use LEDC directly).
5. Open `firmware/scorpion_esp32/scorpion_esp32.ino`, pick **ESP32 Dev Module** and your COM port, then **Upload**.

## 5. C reference tests (optional)

```
gcc reference/tests/test_reference.c reference/joints.c reference/pwm.c -o test_reference
./test_reference
```

Exit code 0 means all tests passed. The compiled binary is ignored by git; don't commit it.

## 6. Point the bridge at your ESP32

Edit `bridge/config.py` and set `SERIAL_PORT` to your COM port (default `"COM3"`). Don't commit your own port number.

## 7. Run the arm

With the servo supply on, the ESP32 plugged in, and the serial monitor closed:

```
python bridge/bridge.py
```

1. The bridge opens the COM port (without resetting the ESP32), waits for `PING` -> `OK`, sends `HOME` (**the servos slowly move to their start positions**, claw first), then starts MARS (about 1 s).
2. A small pygame window opens. **Click it**; keys only register while it has focus.
3. Tap one key at a time first. Each press prints the command and the ESP32's reply, e.g. `J0:1555 -> OK`. Hold a key to repeat (timing: `KEY_REPEAT_*` in `bridge/config.py`).
4. Press `z` to send the arm back to its start position without quitting (MARS restarts, about 1 s).
5. Press `x` or `Esc`, or close the window, to quit. The bridge stops MARS, sends `HOME` (the arm slowly returns to its start position, claw first), then closes the port.

| Key (+ / −) | Joint |
|-------------|-------|
| `q` / `a` | base |
| `w` / `s` | shoulder |
| `e` / `d` | elbow |
| `r` / `f` | wrist pitch (starts at its upper limit, so `r` does nothing until you press `f`) |
| `t` / `g` | wrist roll |
| `y` / `h` | gripper |

Each press moves 5°. Joints stop at their limits, so holding a key past a limit does nothing.

Troubleshooting:

- **Every line ends in `(no reply)`**: wrong `SERIAL_PORT`, or the firmware isn't uploaded.
- **`could not open port`**: the serial monitor or another program still has the port open.
- **Servos jitter or the ESP32 resets when moving**: the servo supply is too weak, or its ground isn't connected to the ESP32 ground.

## 8. Controller

An Xbox controller is the main input; the keyboard (section 7) is the backup. Plug in or pair it before or after starting the bridge; it prints `controller connected: ...`. It works even when the pygame window doesn't have focus.

| Controller | Joint | Keys sent |
|------------|-------|-----------|
| Left stick left / right | base | `q` / `a` |
| Left stick up / down | shoulder | `s` / `w` |
| Right stick up / down | elbow | `e` / `d` |
| LB / LT | wrist pitch | `f` / `r` |
| RB / RT | wrist roll | `g` / `t` |
| A / B | gripper open / close | `h` / `y` |
| Y | reset: slowly move the arm to its start position (keeps running) | `z` |
| X | quit | |

Every joint input above repeats while held, at the same rate as a held key. While a joint key is held on the keyboard, controller movement is ignored. If a joint moves the wrong way, swap its two keys in `CONTROLLER_*` in `bridge/config.py`.

During a reset (Y or `z`) the arm homes before MARS restarts; buttons and keys pressed meanwhile are ignored.

Troubleshooting:

- **No `controller connected` line**: check it shows under *Game Controllers* (`joy.cpl`), then replug it or restart the bridge. The keyboard still works.

## Safety before powering the arm

- Servos run from the **separate 5-6 V supply**, never from the ESP32 or USB.
- Connect the supply ground to the ESP32 ground.
- Keep hands clear on first power-up; the servos can jump to position.
- See [wiring/pin-table.md](wiring/pin-table.md).

## Quick check

| Step | Command | Expected |
|------|---------|----------|
| MARS runs | `java -jar tools/Mars.jar nc sm mips/tests/test_pwm.asm mips/pwm.asm` | Three `PASS` lines |
| Python deps | `python -c "import serial, pygame"` | No errors |
| C reference | `./test_reference` (after building, step 5) | Exit code 0 |
| ESP32 port | `python -m serial.tools.list_ports -v` | Lists the CP210x COM port |
| ESP32 replies | `PING` in the serial monitor (step 4) | `OK` |
| Whole system | `python bridge/bridge.py`, press `q` | `J0:1555 -> OK`, base moves |
| Controller | `python bridge/bridge.py`, push the left stick left | `controller connected: ...`, then `J0:1555 -> OK` |

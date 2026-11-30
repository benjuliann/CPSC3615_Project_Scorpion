# Handoff: status and what's left

Last updated: 2026-11-30. Check items off as you finish them and update this file.

## Done

- **MIPS program runs.** `mips/scorpion.asm` and `mips/joints.asm` are hand-translated from `reference/scorpion.c` and `reference/joints.c`. Given the same keys, the MIPS program prints the same command lines as the C logic, including clamping at both limits.
- **Angle to pulse.** `mips/pwm.asm` is done, and `mips/tests/test_pwm.asm` passes (0 → 500, 90 → 1500, 180 → 2500).
- **Bridge ↔ MARS.** `bridge/bridge.py` can start MARS, send keys, read its output lines in a background thread, and shut MARS down cleanly (`start_mars`, `read_mars_output`, `send_key`, `stop_mars`).
- **Firmware basics.** The ESP32 attaches the 6 servos (GPIO 13, 14, 27, 26, 25, 33) and accepts `PING` and `J<id>:<pulse>`.

Run commands are in [README.md](README.md#running).

## Waiting on calibration

Servo ranges are being measured now. For each joint, record **min, max, center and home in µs**. Then:

- [x] Set `min_angle` / `max_angle` in **both** `reference/scorpion.c` and `mips/scorpion.asm` (`.data`). Keep them identical.
- [x] Set `PULSE_MIN_US_*` / `PULSE_MAX_US_*` in `firmware/scorpion_esp32/config.h`. The gripper's closed limit has to stop before the claw fully closes, so it doesn't stall.
- [ ] Choose the home pose (used by `HOME`).

Write the code below so it reads these values. Then calibration is just typing in numbers, with no code changes.

## Decisions to make (affect several parts)

- [x] **Center is 1400, not 1500.** Resolved: the MIPS/C tables now start at the angles matching the firmware's `START_US` (90, 144, 36, 90, 90, 18), so the first key press is one 5° step. The angle limits are derived from `config.h` (comment in `scorpion.asm` `.data`); if you change `config.h` or `START_US`, recompute them. The firmware starts every servo at 1400 µs, and the shoulder note says its center is 1400. The MIPS formula maps 90° to 1500 and assumes every joint starts at 90°. So the first key press makes the servo jump. Options:
  - start the firmware at 1500;
  - start the MIPS table at a different angle;
  - add a per-joint offset (trim).
- [ ] **Where limits are the source of truth.** The MIPS clamps in degrees and the firmware checks in µs. Pick one and derive the other from it, so they can't disagree.
- [ ] **Who sends `HOME` and `PING`.** The MIPS program only outputs `J` lines. If the bridge sends `HOME` straight to the ESP32, the MIPS joint table no longer matches where the arm is. Either add a home key to the MIPS (and the C), or have the bridge restart MARS after a home.
- [ ] **Controller → keys.** The MIPS works in single key presses of ±5°. The bridge has to turn stick positions into repeated keys. Choose the deadzone and the repeat rate (for example, one key every 50 ms while a stick is past 0.5).
- [ ] **One controller map.** `bridge.py` has `controller_axes` / `controller_buttons`, and `config.py` has empty `CONTROLLER_MAP` / `KEY_MAP`. Keep one set.

## To implement

### Bridge (`bridge/`)
- [x] **Line check:** accept only `J<0-5>:<500-2500>` from MARS, and log and drop anything else. The unused `pulse_min` / `pulse_max` in `bridge.py` are meant for this.
- [x] **Serial:** open `config.SERIAL_PORT` at 115200, forward valid lines, read the `OK` / `ERR` reply for each one, and close the port on shutdown.
- [ ] **Input loop (pygame):**
  - [ ] controller first, keyboard as backup (keyboard done: pygame window, hold a key to repeat, `config.KEY_REPEAT_*`);
  - turn joint + direction into a key: `"qwerty"[joint]` for +, `"asdfgh"[joint]` for −;
  - call `send_key(mars, k)`.
- [x] **Shutdown:** Ctrl+C or closing the window calls `stop_mars` and closes the serial port. `main()` already calls `stop_mars` in a `finally` block.
- [ ] **`tests/fake_esp32.py`:** read lines and reply `OK`, so the whole PC side can be tested without the ESP32.

### Firmware (`firmware/scorpion_esp32/`)
- [ ] **Protocol replies:** the error replies are currently plain sentences. They have to be `ERR BAD_FORMAT`, `ERR BAD_JOINT` and `ERR OUT_OF_RANGE` ([docs/protocol.md](docs/protocol.md)).
- [ ] **Per-joint limits:** check each pulse against the `config.h` macros (put them in arrays). The current check only uses the global 500–2500.
- [ ] **`HOME`:** move all joints to the home pose and reply `OK`.
- [ ] **Failsafe:** if no valid command arrives for `FAILSAFE_MS`, hold position.
- [ ] **Line endings:** `sscanf("J%d:%d")` also accepts input like `J1:1500abc`. Decide whether that should be `BAD_FORMAT`.

### Tools (`tools/`)
- [ ] **`protocol_check.py`:** send the example messages from its docstring and compare the replies. It needs the firmware reply fix above.
- [ ] **`servo_test.py`:** sweep one joint slowly between its limits. This is useful for checking calibration.

### MIPS / C reference
- [ ] (Optional) A MIPS test for `joints.asm` / `clamp`, like `test_pwm.asm`. The C version has one in `reference/tests/test_reference.c`.
- [ ] Any change to `scorpion.c` / `joints.c` has to be made by hand in the matching `.asm` too.

### Docs (`docs/`)
- [ ] **`wiring/pin-table.md`:** the GPIO column still says `TBD`. Fill it in from `config.h` (13, 14, 27, 26, 25, 33).
- [ ] **`user-guide.md`:** control chart. The keys are `q/a w/s e/d r/f t/g y/h`, with `x` to quit. Add the controller buttons once the map is decided.
- [ ] **`report.md`:** every section is still `TODO`.
- [ ] **`protocol.md`:** add the decisions above to "Open questions", and record the calibrated limits.

## Gotchas

- **MARS reads input one line at a time.** In `nc` mode, read_char (syscall 12) reads a whole line and keeps only the first character.
  - Send one key per line (`q\n`).
  - An **empty line or closed stdin crashes MARS**. Quit with `x\n`.
  - MARS prints a blank line when it exits.
- **The MIPS files are assembled together:**
  `java -jar tools/Mars.jar nc sm mips/scorpion.asm mips/joints.asm mips/pwm.asm`.
  `scorpion.asm` alone fails with undefined labels. In the MARS GUI, turn on *Settings → Assemble all files in directory* and *Initialize PC to global 'main'*.
- **Windows PowerShell 5.1 loses the first piped key.** It adds a hidden byte-order mark to piped input. Use Git Bash or type keys by hand. The bridge (Python `subprocess`) is not affected.
- **Run everything from the repo root.** Paths in `bridge/config.py` are relative.
- **The first MARS output takes about 1 s** (Java startup plus assembling). After that it's immediate.

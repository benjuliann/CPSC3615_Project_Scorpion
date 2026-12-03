# scorpion-mips-arm

## Repo layout

```
scorpion-mips-arm/
├── README.md
├── CLAUDE.md
├── HANDOFF.md                    # status + what's left to implement
├── SKELETON.md                   # scaffold spec
├── .gitignore
├── mips/                         # hand-written MIPS (runs in MARS)
│   ├── scorpion.asm              # main program (joint table, input loop, output)
│   ├── joints.asm                # joint table accessors + clamp
│   ├── pwm.asm                   # angle -> pulse width
│   │                             # the three files are assembled together
│   └── tests/
│       └── test_pwm.asm
├── reference/                    # C version, written first, hand-translated to mips/
│   ├── scorpion.c
│   ├── joints.c
│   ├── pwm.c
│   └── tests/
│       └── test_reference.c      # gcc tests for joints.c + pwm.c
├── bridge/                       # Python: controller/keyboard -> MARS -> ESP32
│   ├── bridge.py                 # MARS launch/pipes done; serial + input loop TODO
│   ├── config.py                 # SERIAL_PORT, MIPS_FILES, ...
│   ├── requirements.txt
│   └── tests/
│       └── fake_esp32.py
├── firmware/
│   └── scorpion_esp32/           # ESP32 Arduino sketch (drives the servos)
│       ├── platformio.ini        # PlatformIO project (also opens in Arduino IDE)
│       ├── .gitignore
│       ├── .vscode/
│       │   └── extensions.json
│       ├── scorpion_esp32.ino
│       └── config.h
├── tools/                        # MARS + hardware/protocol test scripts
│   ├── Mars.jar                  # MARS 4.5 simulator
│   ├── servo_test.py
│   └── protocol_check.py
└── docs/
    ├── setup.md                  # install guide
    ├── protocol.md               # serial protocol
    ├── user-guide.md
    ├── report.md
    └── wiring/
        └── pin-table.md
```

## Running

From the repo root. Install steps: [docs/setup.md](docs/setup.md). What's left to build: [HANDOFF.md](HANDOFF.md).

```
# MIPS program: type one key + Enter (q/a base, w/s shoulder, e/d elbow,
# r/f wrist pitch, t/g wrist roll, y/h gripper), x + Enter to quit
java -jar tools/Mars.jar nc sm mips/scorpion.asm mips/joints.asm mips/pwm.asm

# MIPS angle -> pulse test
java -jar tools/Mars.jar nc sm mips/tests/test_pwm.asm mips/pwm.asm

# Bridge: set SERIAL_PORT in bridge/config.py, plug in the ESP32, then run.
# Xbox controller is the main input (chart: docs/setup.md section 8).
# Keyboard backup: focus the pygame window; same keys (hold to repeat),
# z to reset to the start position, x or Esc to quit.
python bridge/bridge.py
```

Don't pipe keys into MARS from Windows PowerShell 5.1: the first key is lost. Use Git Bash or type them. See [CLAUDE.md](CLAUDE.md) for the other MARS input quirks.

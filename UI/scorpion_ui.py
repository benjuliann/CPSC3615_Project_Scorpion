"""
scorpion_ui.py - Scorpion arm controller UI (scorpion-mips-arm).

Same behaviour as the repo docs: joint table / start angles / 5-degree step
(reference/scorpion.c), pulse = 500 + angle*2000/180 and J<id>:<pulse> lines
(docs/protocol.md), Xbox mapping + 0.5 deadzone + 250/60 ms hold-repeat
(bridge/config.py). Keyboard backup: qwerty = joint +, asdfgh = joint -,
Z = reset, X/Esc = quit.

    pip install pygame            # pyserial only needed for --port
    python3 UI/scorpion_ui.py                  # protocol lines -> stdout
    python3 UI/scorpion_ui.py --port COM3      # ... and to the ESP32
"""

import argparse
import sys
import pygame

# --- repo data -------------------------------------------------------------
NAMES = ["Base", "Shoulder", "Elbow", "Wrist Pitch", "Wrist Roll", "Claw"]
START = [90, 144, 36, 90, 90, 18]
MIN_A = [5, 0, 0, 0, 0, 0]
MAX_A = [175, 180, 180, 90, 180, 63]
STEP, DEADZONE = 5, 0.5
REPEAT_DELAY, REPEAT_EVERY = 250, 60        # ms (bridge/config.py)
UP, DOWN = "qwerty", "asdfgh"              # + / - key per joint (scorpion.c)

# controller -> key tables (bridge/config.py CONTROLLER_AXES / HOLD_BUTTONS)
AXIS_KEYS = [(0, +1, "a"), (0, -1, "q"),     # left stick X -> base - / +
             (1, +1, "w"), (1, -1, "s"),     # left stick Y -> shoulder + / -
             (3, -1, "e"), (3, +1, "d")]     # right stick Y -> elbow + / -
TRIG_KEYS = [(4, "r"), (5, "t")]            # LT -> wrist pitch +, RT -> wrist roll +
BTN_KEYS = {4: "f", 5: "g", 0: "h", 1: "y"}  # LB, RB, A (claw open), B (claw close)
BTN_NAMES = {0: "A", 1: "B", 2: "X", 3: "Y", 4: "LB", 5: "RB",
             6: "BACK", 7: "START", 9: "LSB", 10: "RSB"}

pulse = lambda a: 500 + a * 2000 // 180     # reference/pwm.c
clamp = lambda j, a: max(MIN_A[j], min(MAX_A[j], a))

# --- colours ---------------------------------------------------------------
BG, PANEL, LINE = (18, 20, 24), (28, 31, 38), (200, 205, 215)
MUTED, IDLE, BAR = (130, 138, 150), (70, 76, 88), (45, 49, 58)
ACCENT, BLUE, GREEN = (255, 176, 32), (84, 160, 255), (150, 220, 150)
BTN_RGB = {"Y": (240, 200, 60), "B": (220, 70, 60),
           "A": (80, 190, 90), "X": (70, 130, 230)}
W, H = 1280, 760

class Output:
    """Protocol lines -> stdout (+ serial with --port); keeps the on-screen log."""

    def __init__(self, port, baud=115200):
        self.log, self.serial = [], None
        self.status = "stdout only"
        if port:
            try:
                import serial
                self.serial = serial.Serial(port, baud, timeout=0)
                self.status = f"serial {port} @ {baud}"
            except Exception as exc:
                self.status = f"serial unavailable ({exc})"

    def send(self, line):
        print(line, flush=True)
        self.log = (self.log + [line])[-8:]
        if self.serial:
            self.serial.write((line + "\n").encode("ascii"))

class Pad:
    """Keyboard + first Xbox controller, polled into held keys / buttons."""

    def __init__(self):
        self.joy = None
        self.name = None
        self._rest = {}               # trigger axis -> resting value
        self.stick_l = self.stick_r = (0.0, 0.0)
        self.lt = self.rt = 0.0
        self.connect()

    def connect(self):
        if self.joy is None and pygame.joystick.get_count():
            self.joy = pygame.joystick.Joystick(0)
            self.joy.init()
            self.name = self.joy.get_name()

    def _trigger(self, axis):
        raw = self.joy.get_axis(axis)
        rest = self._rest.setdefault(axis, raw)
        return max(0.0, (raw + 1) / 2) if rest < -0.5 else max(0.0, raw)

    def poll(self):
        held, btns = set(), set()
        keys = pygame.key.get_pressed()
        for ch in UP + DOWN:
            if keys[getattr(pygame, "K_" + ch)]:
                held.add(ch)
        if keys[pygame.K_z]:
            btns.add("RESET")
        if keys[pygame.K_x] or keys[pygame.K_ESCAPE]:
            btns.add("QUIT")

        lx = ly = rx = ry = self.lt = self.rt = 0.0
        if self.joy:
            lx, ly, ry = (self.joy.get_axis(a) for a in (0, 1, 3))
            rx = self.joy.get_axis(2) if self.joy.get_numaxes() > 2 else 0.0
            self.lt, self.rt = self._trigger(4), self._trigger(5)
            vals = {0: lx, 1: ly, 3: ry}
            for axis, direction, key in AXIS_KEYS:
                if vals[axis] * direction > DEADZONE:
                    held.add(key)
            for axis, key in TRIG_KEYS:
                if (self.lt if axis == 4 else self.rt) > DEADZONE:
                    held.add(key)
            for idx, name in BTN_NAMES.items():
                if idx < self.joy.get_numbuttons() and self.joy.get_button(idx):
                    btns.add(name)
            held |= {BTN_KEYS[i] for i in BTN_KEYS if BTN_NAMES[i] in btns}
            if "Y" in btns:
                btns.add("RESET")
            if "X" in btns:
                btns.add("QUIT")

        soft = lambda v: v if abs(v) > 0.08 else 0.0   # drawing only
        self.stick_l, self.stick_r = (soft(lx), soft(ly)), (soft(rx), soft(ry))
        return held, btns

# --- drawing ---------------------------------------------------------------
def text(scr, font, s, x, y, color=MUTED, center=False):
    img = font.render(s, True, color)
    scr.blit(img, img.get_rect(center=(x, y)) if center else (x, y))

def stick(scr, font, x, y, vec, active, label, lx, ly):
    pygame.draw.circle(scr, BAR, (x, y), 52)
    pygame.draw.circle(scr, LINE, (x, y), 52, 2)
    knob = (int(x + vec[0] * 20), int(y + vec[1] * 20))
    pygame.draw.circle(scr, ACCENT if active else IDLE, knob, 30)
    text(scr, font, label, lx, ly, ACCENT if active else MUTED, center=True)

def draw_pad(scr, F, pad, held, btns):
    """Full Xbox-style pad - every part except the centre Guide circle."""
    cx, cy = 330, 330
    # body + grips
    pygame.draw.ellipse(scr, PANEL, (cx - 260, cy - 190, 520, 330))
    pygame.draw.ellipse(scr, PANEL, (cx - 285, cy - 60, 130, 260))
    pygame.draw.ellipse(scr, PANEL, (cx + 155, cy - 60, 130, 260))
    pygame.draw.ellipse(scr, LINE, (cx - 260, cy - 190, 520, 330), 2)

    # triggers + bumpers
    for name, key, x, w, y in (("LT", "r", cx - 215, 90, cy - 235),
                               ("RT", "t", cx + 125, 90, cy - 235),
                               ("LB", "f", cx - 230, 110, cy - 200),
                               ("RB", "g", cx + 120, 110, cy - 200)):
        on = key in held
        pygame.draw.rect(scr, ACCENT if on else BAR, (x, y, w, 25), border_radius=8)
        lx = x - 22 if name in ("LT", "LB") else x + w + 22
        text(scr, F["s"], name, lx, y + 12, ACCENT if on else MUTED, center=True)
    pygame.draw.rect(scr, BLUE, (cx - 215, cy - 206, int(90 * pad.lt), 4))
    pygame.draw.rect(scr, BLUE, (cx + 125, cy - 206, int(90 * pad.rt), 4))

    # sticks
    stick(scr, F["s"], cx - 130, cy - 60, pad.stick_l,
          bool({"q", "a", "w", "s"} & held), "LSB", cx - 262, cy - 60)
    stick(scr, F["s"], cx + 55, cy + 55, pad.stick_r,
          bool({"e", "d"} & held), "RSB", cx + 55, cy + 148)

    # d-pad (drawn for completeness; not mapped in the repo)
    dpx, dpy = cx - 55, cy + 55
    pygame.draw.rect(scr, BAR, (dpx - 16, dpy - 44, 32, 88), border_radius=6)
    pygame.draw.rect(scr, BAR, (dpx - 44, dpy - 16, 88, 32), border_radius=6)
    text(scr, F["s"], "D-PAD", dpx, cy + 148, MUTED, center=True)

    # back / start (small side buttons - no centre circle)
    for dx, name in ((-62, "BACK"), (62, "START")):
        pygame.draw.circle(scr, BAR, (cx + dx, cy - 28), 11)
        text(scr, F["s"], name, cx + dx, cy - 205, MUTED, center=True)

    # ABXY
    for name, (bx, by) in {"Y": (cx + 185, cy - 95), "X": (cx + 140, cy - 50),
                           "B": (cx + 230, cy - 50), "A": (cx + 185, cy - 5)}.items():
        pygame.draw.circle(scr, ACCENT if name in btns else BTN_RGB[name], (bx, by), 21)
        text(scr, F["b"], name, bx, by, (15, 15, 15), center=True)

def draw_joints(scr, F, angles, held):
    text(scr, F["h"], "JOINTS", 700, 110, LINE)
    for j in range(6):
        y = 158 + j * 74
        on = UP[j] in held or DOWN[j] in held
        text(scr, F["m"], f"J{j}  {NAMES[j]}", 700, y, ACCENT if on else LINE)
        text(scr, F["s"], f"{angles[j]:3d} deg   {pulse(angles[j]):4d} us"
                          f"   [{UP[j]} + / {DOWN[j]} -]", 930, y + 3)
        pygame.draw.rect(scr, BAR, (700, y + 30, 520, 14), border_radius=7)
        frac = (angles[j] - MIN_A[j]) / max(1, MAX_A[j] - MIN_A[j])
        pygame.draw.rect(scr, BLUE, (700, y + 30, int(520 * frac), 14), border_radius=7)
        text(scr, F["s"], f"{MIN_A[j]}-{MAX_A[j]}", 1230, y + 28)

def draw_log(scr, F, log):
    text(scr, F["s"], "COMMAND LOG  (docs/protocol.md format)", 36, H - 118)
    for i, line in enumerate(log[-5:]):
        text(scr, F["m"], line, 36, H - 96 + i * 18, GREEN)

# --- main ------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Scorpion arm controller UI")
    ap.add_argument("--port", help="ESP32 serial port, e.g. COM3 (default: stdout only)")
    ap.add_argument("--baud", type=int, default=115200)
    args = ap.parse_args()

    pygame.init()
    pygame.joystick.init()
    scr = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Scorpion - Controller UI")
    F = {"h": pygame.font.SysFont("consolas", 26, bold=True),
         "m": pygame.font.SysFont("consolas", 20),
         "s": pygame.font.SysFont("consolas", 15),
         "b": pygame.font.SysFont("consolas", 18, bold=True)}

    out, pad = Output(args.port, args.baud), Pad()
    angles = list(START)
    next_repeat = {}                  # key -> ms time of next step
    reset_held = False
    clock = pygame.time.Clock()

    def step(key):
        j = (UP + DOWN).index(key) % 6
        new = clamp(j, angles[j] + (STEP if key in UP else -STEP))
        if new != angles[j]:
            angles[j] = new
            out.send(f"J{j}:{pulse(new)}")

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.JOYDEVICEADDED:
                pad.connect()

        held, btns = pad.poll()
        now = pygame.time.get_ticks()
        if "QUIT" in btns:
            break
        if "RESET" in btns and not reset_held:      # Y button / Z key, once per press
            angles = list(START)
            for j in range(5, -1, -1):              # J5 -> J0, like firmware HOME
                out.send(f"J{j}:{pulse(angles[j])}")
        reset_held = "RESET" in btns

        for key in list(next_repeat):               # hold-repeat (250 ms, then 60 ms)
            if key not in held:
                del next_repeat[key]
        for key in held:
            if key not in next_repeat or now >= next_repeat[key]:
                step(key)
                first = key not in next_repeat
                next_repeat[key] = now + (REPEAT_DELAY if first else REPEAT_EVERY)

        scr.fill(BG)
        text(scr, F["h"], "THE SCORPION - 6DOF ARM", 36, 26, LINE)
        text(scr, F["s"], f"input: {pad.name or 'keyboard mode'}    output: {out.status}",
             36, 58)
        draw_pad(scr, F, pad, held, btns)
        draw_joints(scr, F, angles, held)
        draw_log(scr, F, out.log)
        text(scr, F["s"], "Y / Z = reset to start    X / Esc = quit", 700, H - 40)
        pygame.display.flip()
        clock.tick(120)

    pygame.quit()
    return 0

if __name__ == "__main__":
    sys.exit(main())

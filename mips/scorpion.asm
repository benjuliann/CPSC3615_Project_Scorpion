# =============================================================================
# scorpion.asm - The Scorpion: main MIPS program
#
# Purpose : Reads input (controller or keyboard, via bridge.py) from stdin, updates the joint table, clamps
#           angles to limits, converts angle -> pulse width, and prints
#           command lines (e.g. "J1:1500") to stdout for bridge.py.
# Owner   : MIPS team
# Run     : Launched headless by bridge/bridge.py:
#               java -jar tools/Mars.jar nc sm mips/scorpion.asm mips/joints.asm mips/pwm.asm
#           Can also be opened and run in the MARS GUI for testing
#           (with "assemble all files in directory" on).
# Protocol: see docs/protocol.md
# C ref   : reference/scorpion.c (hand-translated, not compiler output)
# =============================================================================

        .eqv STEP 5                 # degrees moved per key press

        .data
# -----------------------------------------------------------------------------
# Joint table (used by joints.asm)
# Index: 0 base, 1 shoulder, 2 elbow, 3 wrist pitch, 4 wrist roll, 5 gripper
# Calibrated on the arm. Derived from firmware/scorpion_esp32/config.h
# (PULSE_MIN/MAX_US_*) and START_US in scorpion_esp32.ino, using
# angle = (pulse - 500) * 180 / 2000, rounded inward so angle_to_pulse never
# goes past a firmware limit. Change them together.
#   start: 1500 2100  900 1500 1500  700 us
#   min:    550  500  500  500  500  500 us   (base 5 -> 555)
#   max:   2450 2500 2500 1500 2500 1200 us   (base 175 -> 2444)
# -----------------------------------------------------------------------------
        .globl current_angle, target_angle, min_angle, max_angle
current_angle:  .word  90, 144,  36,  90,  90,  18
target_angle:   .word  90, 144,  36,  90,  90,  18
min_angle:      .word   5,   0,   0,   0,   0,   0
max_angle:      .word 175, 180, 180,  90, 180,  63

# -----------------------------------------------------------------------------
# Strings
# Key for joint j is up_keys[j] (+STEP) or down_keys[j] (-STEP).
#   q/a base, w/s shoulder, e/d elbow, r/f wrist pitch, t/g wrist roll,
#   y/h gripper, x quits.
# -----------------------------------------------------------------------------
up_keys:        .asciiz "qwerty"
down_keys:      .asciiz "asdfgh"

        .text
        .globl main
# -----------------------------------------------------------------------------
# main - main loop
# read input -> update target -> clamp -> angle-to-pulse -> output
# Never returns (exits via syscall 10), so $ra / $s registers are not saved.
#   $s0 = c, $s1 = joint, $s2 = step, $s3 = angle, $s4 = pulse
# -----------------------------------------------------------------------------
main:
loop:
        # ---- Input handling ----
        # In MARS "nc" mode read_char reads a whole line and returns its
        # first char, so the bridge must send ONE key per line ("q\n").
        # An empty line or closed stdin crashes MARS; send 'x' to quit.
        li   $v0, 12                # read_char
        syscall
        move $s0, $v0               # c
        beq  $s0, 'x', exit         # 'x' quits
        blez $s0, exit              # EOF (0 or -1) quits

        li   $s2, STEP              # step = STEP
        la   $a0, up_keys
        move $a1, $s0
        jal  find_key               # joint = find_key(up_keys, c)
        move $s1, $v0
        bne  $s1, -1, have_joint

        li   $s2, -STEP             # step = -STEP
        la   $a0, down_keys
        move $a1, $s0
        jal  find_key               # joint = find_key(down_keys, c)
        move $s1, $v0
        beq  $s1, -1, loop          # ignore other chars, e.g. '\n'

have_joint:
        # ---- Limit clamping (joints.asm) ----
        move $a0, $s1
        jal  get_target
        add  $a1, $v0, $s2          # get_target(joint) + step
        move $a0, $s1
        jal  clamp
        move $s3, $v0               # angle = clamp(...)

        move $a0, $s1
        move $a1, $s3
        jal  set_target             # set_target(joint, angle)

        # ---- Angle-to-pulse call (pwm.asm) ----
        move $a0, $s3
        jal  angle_to_pulse
        move $s4, $v0               # pulse

        # ---- Command-line output: "J<id>:<pulse_us>\n" ----
        li   $a0, 'J'
        li   $v0, 11                # print_char
        syscall
        move $a0, $s1
        li   $v0, 1                 # print_int
        syscall
        li   $a0, ':'
        li   $v0, 11
        syscall
        move $a0, $s4
        li   $v0, 1
        syscall
        li   $a0, '\n'
        li   $v0, 11
        syscall

        move $a0, $s1
        move $a1, $s3
        jal  set_current            # set_current(joint, angle)
        j    loop

# -----------------------------------------------------------------------------
# Exit
# -----------------------------------------------------------------------------
exit:
        li   $v0, 10
        syscall

# -----------------------------------------------------------------------------
# find_key - return the index of c in keys (0-5), or -1 if not found.
#   $a0 = keys address, $a1 = c, $v0 = index   (leaf)
# -----------------------------------------------------------------------------
find_key:
        li   $t0, 0                 # i = 0
fk_loop:
        bge  $t0, 6, fk_none
        add  $t1, $a0, $t0
        lb   $t2, 0($t1)            # keys[i]
        beq  $t2, $a1, fk_found
        addi $t0, $t0, 1
        j    fk_loop
fk_found:
        move $v0, $t0
        jr   $ra
fk_none:
        li   $v0, -1
        jr   $ra

# scorpion.asm - main program (C version: reference/scorpion.c)
# Reads one key per line from stdin, prints "J<id>:<pulse_us>" per move.
# Run: java -jar tools/Mars.jar nc sm mips/scorpion.asm mips/joints.asm mips/pwm.asm

        .eqv STEP 5                 # degrees per key press

        .data
# Joint table. Index: 0 base, 1 shoulder, 2 elbow, 3 wrist pitch, 4 wrist roll, 5 gripper
# Start angles must match START_US in scorpion_esp32.ino (HOME position).
        .globl current_angle, target_angle, min_angle, max_angle
current_angle:  .word  90, 144,  36,  90,  90,  18
target_angle:   .word  90, 144,  36,  90,  90,  18
min_angle:      .word   5,   0,   0,   0,   0,   0
max_angle:      .word 175, 180, 180,  90, 180,  63

up_keys:        .asciiz "qwerty"    # +STEP for joint j
down_keys:      .asciiz "asdfgh"    # -STEP for joint j

        .text
        .globl main
# $s0 = c, $s1 = joint, $s2 = step, $s3 = angle, $s4 = pulse
# main never returns, so $ra / $s registers are not saved.
main:
loop:
        # MARS "nc" mode: read_char reads a whole line and returns its first char.
        # An empty line or closed stdin crashes MARS, so the bridge quits with 'x'.
        li   $v0, 12                # read_char
        syscall
        move $s0, $v0
        beq  $s0, 'x', exit
        blez $s0, exit              # EOF

        li   $s2, STEP
        la   $a0, up_keys
        move $a1, $s0
        jal  find_key
        move $s1, $v0
        bne  $s1, -1, have_joint

        li   $s2, -STEP
        la   $a0, down_keys
        move $a1, $s0
        jal  find_key
        move $s1, $v0
        beq  $s1, -1, loop          # not a joint key

have_joint:
        move $a0, $s1
        jal  get_target
        add  $a1, $v0, $s2
        move $a0, $s1
        jal  clamp
        move $s3, $v0               # angle = clamp(joint, target + step)

        move $a0, $s1
        move $a1, $s3
        jal  set_target

        move $a0, $s3
        jal  angle_to_pulse
        move $s4, $v0

        # print "J<joint>:<pulse>\n"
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
        jal  set_current
        j    loop

exit:
        li   $v0, 10
        syscall

# find_key($a0 = keys, $a1 = c) -> $v0 = index of c in keys (0-5), or -1
find_key:
        li   $t0, 0
fk_loop:
        bge  $t0, 6, fk_none
        add  $t1, $a0, $t0
        lb   $t2, 0($t1)
        beq  $t2, $a1, fk_found
        addi $t0, $t0, 1
        j    fk_loop
fk_found:
        move $v0, $t0
        jr   $ra
fk_none:
        li   $v0, -1
        jr   $ra

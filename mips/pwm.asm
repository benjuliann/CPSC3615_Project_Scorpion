# pwm.asm - angle to pulse width (C version: reference/pwm.c)
# angle_to_pulse($a0 = angle 0-180) -> $v0 = 500 + angle * 2000 / 180 (us)

        .globl angle_to_pulse
angle_to_pulse:
    li   $t0, 2000
    mul  $t1, $a0, $t0
    li   $t2, 180
    div  $t1, $t2
    mflo $t1
    addi $v0, $t1, 500
    jr   $ra

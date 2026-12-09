/* pwm.c - C version of mips/pwm.asm */

/* Angle 0-180 -> pulse width in us (0 -> 500, 90 -> 1500, 180 -> 2500) */
int angle_to_pulse(int angle) {
    return 500 + (angle * 2000) / 180;
}

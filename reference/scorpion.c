/*
 * scorpion.c - C version of mips/scorpion.asm, translated to MIPS by hand.
 * Build (optional, PC only): gcc reference/scorpion.c reference/joints.c reference/pwm.c
 */

#include <stdio.h>

int  get_target(int joint);
void set_target(int joint, int angle);
void set_current(int joint, int angle);
int  clamp(int joint, int angle);
int  angle_to_pulse(int angle);

/* Index: 0 base, 1 shoulder, 2 elbow, 3 wrist pitch, 4 wrist roll, 5 gripper
 * Start angles must match START_US in scorpion_esp32.ino (HOME position). */
int current_angle[6] = { 90, 144,  36,  90,  90,  18};
int target_angle[6]  = { 90, 144,  36,  90,  90,  18};
int min_angle[6]     = {  5,   0,   0,   0,   0,   0};
int max_angle[6]     = {175, 180, 180,  90, 180,  63};

#define STEP 5      /* degrees per key press */

char up_keys[]   = "qwerty";    /* +STEP for joint j */
char down_keys[] = "asdfgh";    /* -STEP for joint j */

/* Index of c in keys (0-5), or -1 */
int find_key(char keys[], int c) {
    for (int i = 0; i < 6; i++) {
        if (keys[i] == c) {
            return i;
        }
    }
    return -1;
}

int main(void) {
    while (1) {
        int c = getchar();
        if (c == EOF || c == 'x') {
            break;
        }

        int step = STEP;
        int joint = find_key(up_keys, c);
        if (joint == -1) {
            step = -STEP;
            joint = find_key(down_keys, c);
        }
        if (joint == -1) {
            continue;       /* not a joint key */
        }

        int angle = clamp(joint, get_target(joint) + step);
        set_target(joint, angle);
        int pulse = angle_to_pulse(angle);
        printf("J%d:%d\n", joint, pulse);
        set_current(joint, angle);
    }
    return 0;
}

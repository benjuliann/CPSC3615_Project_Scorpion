/* joints.c - C version of mips/joints.asm. Table is defined in scorpion.c. */

extern int current_angle[6];
extern int target_angle[6];
extern int min_angle[6];
extern int max_angle[6];

int get_current(int joint) {
    return current_angle[joint];
}

void set_current(int joint, int angle) {
    current_angle[joint] = angle;
}

int get_target(int joint) {
    return target_angle[joint];
}

void set_target(int joint, int angle) {
    target_angle[joint] = angle;
}

int get_min(int joint) {
    return min_angle[joint];
}

int get_max(int joint) {
    return max_angle[joint];
}

/* Clamp angle to the joint's [min, max] */
int clamp(int joint, int angle) {
    if (angle < min_angle[joint]) {
        return min_angle[joint];
    }
    if (angle > max_angle[joint]) {
        return max_angle[joint];
    }
    return angle;
}

# joints.asm - joint table accessors (C version: reference/joints.c)
# Table is defined in scorpion.asm; joint j is at label + j*4.
# All leaf routines: $a0 = joint, $a1 = angle, $v0 = result.

        .text
        .globl get_current, set_current, get_target, set_target
        .globl get_min, get_max, clamp

get_current:
        sll  $t0, $a0, 2
        lw   $v0, current_angle($t0)
        jr   $ra

set_current:
        sll  $t0, $a0, 2
        sw   $a1, current_angle($t0)
        jr   $ra

get_target:
        sll  $t0, $a0, 2
        lw   $v0, target_angle($t0)
        jr   $ra

set_target:
        sll  $t0, $a0, 2
        sw   $a1, target_angle($t0)
        jr   $ra

get_min:
        sll  $t0, $a0, 2
        lw   $v0, min_angle($t0)
        jr   $ra

get_max:
        sll  $t0, $a0, 2
        lw   $v0, max_angle($t0)
        jr   $ra

# clamp angle to the joint's [min, max]
clamp:
        sll  $t0, $a0, 2
        lw   $t1, min_angle($t0)
        blt  $a1, $t1, clamp_ret
        lw   $t1, max_angle($t0)
        bgt  $a1, $t1, clamp_ret
        move $v0, $a1
        jr   $ra
clamp_ret:
        move $v0, $t1
        jr   $ra

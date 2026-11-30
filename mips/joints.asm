# =============================================================================
# joints.asm - Joint table accessor routines
#
# Purpose : Routines for reading/writing the joint table defined in
#           scorpion.asm (current angle, target angle, min, max per joint).
# Owner   : MIPS team
# C ref   : reference/joints.c (hand-translated, not compiler output)
# Run     : Not run on its own. Assembled together with scorpion.asm:
#               java -jar tools/Mars.jar nc sm mips/scorpion.asm mips/joints.asm mips/pwm.asm
#
# The joint table is four .word arrays of 6 entries (one per joint), defined
# in scorpion.asm. Joint j is at  label + j*4.
#
# Calling convention (all routines, leaf, only $t registers used):
#     $a0 = joint id (0-5)
#     $a1 = angle    (setters / clamp only)
#     $v0 = result   (getters / clamp only)
# =============================================================================

        .text
        .globl get_current, set_current, get_target, set_target
        .globl get_min, get_max, clamp

# get_current - return current angle of joint
get_current:
        sll  $t0, $a0, 2            # offset = joint * 4
        lw   $v0, current_angle($t0)
        jr   $ra

# set_current - set current angle of joint
set_current:
        sll  $t0, $a0, 2
        sw   $a1, current_angle($t0)
        jr   $ra

# get_target - return target angle of joint
get_target:
        sll  $t0, $a0, 2
        lw   $v0, target_angle($t0)
        jr   $ra

# set_target - set target angle of joint
set_target:
        sll  $t0, $a0, 2
        sw   $a1, target_angle($t0)
        jr   $ra

# get_min - return min angle of joint
get_min:
        sll  $t0, $a0, 2
        lw   $v0, min_angle($t0)
        jr   $ra

# get_max - return max angle of joint
get_max:
        sll  $t0, $a0, 2
        lw   $v0, max_angle($t0)
        jr   $ra

# clamp - clamp an angle to a joint's min/max
clamp:
        sll  $t0, $a0, 2
        lw   $t1, min_angle($t0)
        blt  $a1, $t1, clamp_ret    # angle < min -> return min
        lw   $t1, max_angle($t0)
        bgt  $a1, $t1, clamp_ret    # angle > max -> return max
        move $v0, $a1               # in range -> return angle
        jr   $ra
clamp_ret:
        move $v0, $t1
        jr   $ra

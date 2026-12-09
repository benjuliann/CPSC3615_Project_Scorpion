# test_pwm.asm - checks angle_to_pulse
# Run: java -jar tools/Mars.jar nc sm mips/tests/test_pwm.asm mips/pwm.asm

        .data
angles:     .word 0, 90, 180
expected:   .word 500, 1500, 2500
str_arrow:  .asciiz " -> "
str_pass:   .asciiz "  PASS\n"
str_fail:   .asciiz "  FAIL\n"

        .text
        .globl main
main:
        li   $s0, 0

loop:
        bge  $s0, 3, done
        sll  $t0, $s0, 2
        lw   $s1, angles($t0)
        lw   $s2, expected($t0)

        move $a0, $s1
        jal  angle_to_pulse
        move $s3, $v0

        # print "<angle> -> <pulse>  PASS/FAIL"
        move $a0, $s1
        li   $v0, 1
        syscall
        la   $a0, str_arrow
        li   $v0, 4
        syscall
        move $a0, $s3
        li   $v0, 1
        syscall
        la   $a0, str_pass
        beq  $s3, $s2, print_result
        la   $a0, str_fail
print_result:
        li   $v0, 4
        syscall

        addi $s0, $s0, 1
        j    loop

done:
        li   $v0, 10
        syscall

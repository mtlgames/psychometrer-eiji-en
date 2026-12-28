; R3000A. The build runs armips from the temporary disc tree.
.psx
.open "SLPS_018.69", 0x8000F800

; All callers pass NUL-terminated EXE rows. Ignore hardcoded Japanese counts.
.org 0x80011748
    j menuNext
    lbu t0, 0(s2)

; A pair has 9C..FA in the first byte and 20..7E in the second.
; Preserve the SJIS path for game-generated digits and spaces.
.org 0x80039E5C
    j selectPair
    andi a0, v0, 0xffff

; Reuse the start of the Japanese kanji bitmap array in English builds only.
.org 0x800584F8
menuNext:
    andi a3, s5, 0xff
    beq t0, zero, menuReturn
    nop
    j 0x80011708
    nop
menuReturn:
    j 0x80011754
    nop

selectPair:
    srl t1, a0, 8
    addiu t1, t1, -0x9c
    sltiu t0, t1, 95
    bne t0, zero, drawPair
    andi t2, a0, 0xff
    j 0x80039E64
    sltu at, a0, at

drawPair:
    ; 64 bytes per letter, 13 rows plus padding. Palette index = 4 * colour + 3.
    addiu t2, t2, -0x20
    sll t1, t1, 6
    sll t2, t2, 6
    lui t0, 0x8006
    addiu t0, t0, -0x7a00
    addu t1, t1, t0
    addu t2, t2, t0
    sll t3, s0, 2
    addiu t3, t3, 3
    andi t3, t3, 15
    move t4, s4
    addiu t5, t4, 104
pairRow:
    lw t6, 0(t1)
    lw t7, 0(t2)
    multu t6, t3
    addiu t1, t1, 4
    addiu t2, t2, 4
    mflo t6
    addiu t4, t4, 8
    nop
    multu t7, t3
    mflo t7
    sll t8, t7, 28
    srl t7, t7, 4
    or t6, t6, t8
    sw t6, -8(t4)
    bne t4, t5, pairRow
    sw t7, -4(t4)
    j 0x8003A330
    nop
.org 0x80058600
    .incbin "letters.bin"
.close

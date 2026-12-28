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

; Movie text (tools/moviesub.py). The player 0x8003B114 keeps the movie number in s0.
.definelabel movieData, 0x8005B000
.definelabel movieStage, 0x8005F000

; Filled by tools/insert.py: sector and sector count of each movie's block, by movie number.
.definelabel movieTable, 0x8005A000 ; 22 * 8 bytes, Python's to write

; In place of the call that turns the movie's sector into a CD position: load the block first.
.org 0x8005A0B0
movieLoad:
    addiu sp, sp, -0x30
    sw ra, 0x2c(sp)
    sw a0, 0x20(sp)
    sw a1, 0x24(sp)
    li t0, movieData
    sw zero, 0(t0)
    sltiu t1, s0, 22
    beq t1, zero, loadDone
    sll t1, s0, 3
    li t2, movieTable
    addu t2, t2, t1
    lw t3, 4(t2)
    lw t4, 0(t2)
    beq t3, zero, loadDone
    sw t3, 0x28(sp)
    sw t4, 0x1c(sp)
    li a0, 9
    move a1, zero
    jal 0x8003E71C
    move a2, zero
    lw a0, 0x1c(sp)
    jal 0x8003E540
    addiu a1, sp, 0x10
    addiu a0, sp, 0x10
    lw a1, 0x28(sp)
    li a2, movieData
    jal 0x8003EC90
    move a3, zero
loadWait:
    jal 0x8003EDC0
    move a0, zero
    bgtz v0, loadWait
    nop
    beq v0, zero, loadDone
    li t0, movieData
    sw zero, 0(t0)
loadDone:
    lw a0, 0x20(sp)
    lw a1, 0x24(sp)
    lw ra, 0x2c(sp)
    nop
    j 0x80028EE0
    addiu sp, sp, 0x30

; In place of PutDispEnv: draw on the finished picture before it is shown. a0 = DISPENV.
movieDraw:
    addiu sp, sp, -0x38
    sw ra, 0x34(sp)
    sw s1, 0x20(sp)
    sw s2, 0x24(sp)
    sw s3, 0x28(sp)
    sw s4, 0x2c(sp)
    sw s5, 0x30(sp)
    move s1, a0
    li t0, movieData
    lw s4, 0(t0)
    lh s2, 2(a0)
    beq s4, zero, drawDone
    addiu s3, t0, 4
    ; Black the bar under the picture: the last subtitle may still be on it.
    addiu t1, s2, 208
    sh zero, 0x10(sp)
    sh t1, 0x12(sp)
    li t2, 320
    sh t2, 0x14(sp)
    li t2, 32
    sh t2, 0x16(sp)
    addiu a0, sp, 0x10
    move a1, zero
    move a2, zero
    jal 0x80025834
    move a3, zero
    ; The sector header already names the next picture, counted from 1.
    lw t0, -0x7ec8(gp)
    nop
    lw s5, 8(t0)
    nop
    addiu s5, s5, -2
recordLoop:
    lhu t0, 0(s3)
    lhu t1, 2(s3)
    subu t2, s5, t0
    subu t3, t1, t0
    sltu t3, t3, t2
    bne t3, zero, nextRecord
    nop
    lhu t0, 4(s3)
    lhu t1, 6(s3)
    lhu t2, 8(s3)
    lhu t3, 10(s3)
    addu t1, t1, s2
    sh t0, 0x10(sp)
    sh t1, 0x12(sp)
    sh t2, 0x14(sp)
    sh t3, 0x16(sp)
    mult t2, t3
    lhu t4, 12(s3)
    lhu t5, 14(s3)
    lw t6, 16(s3)
    li t0, movieData
    mflo t7
    addu t6, t6, t0
    li t1, movieStage
    move t2, zero
pixelLoop:
    andi t3, t2, 31
    bne t3, zero, pixelHave
    nop
    lw t8, 0(t6)
    addiu t6, t6, 4
pixelHave:
    andi t9, t8, 1
    beq t9, zero, pixelStore
    move t3, t4
    move t3, t5
pixelStore:
    sh t3, 0(t1)
    addiu t1, t1, 2
    addiu t2, t2, 1
    bne t2, t7, pixelLoop
    srl t8, t8, 1
    addiu a0, sp, 0x10
    li a1, movieStage
    jal 0x800258C4
    nop
    jal 0x800257CC
    move a0, zero
nextRecord:
    addiu s4, s4, -1
    bne s4, zero, recordLoop
    addiu s3, s3, 20
drawDone:
    jal 0x800257CC
    move a0, zero
    move a0, s1
    lw ra, 0x34(sp)
    lw s1, 0x20(sp)
    lw s2, 0x24(sp)
    lw s3, 0x28(sp)
    lw s4, 0x2c(sp)
    lw s5, 0x30(sp)
    j 0x80025C74
    addiu sp, sp, 0x38

; Memory card title "PSYCHOMETRER EIJI(A) 00": the save code at 0x80047FEC writes the slot letter, tens and
; units at fixed offsets of its copy; the English ones are 12 bytes further in.
.org 0x80048024
    sb v0, -0x883(at)
.org 0x80048030
    sb v0, -0x883(at)
.org 0x8004807C
    sb v0, -0x87E(at)
.org 0x80048084
    sb v0, -0x880(at)
.org 0x80048090
    sb v0, -0x87D(at)
.org 0x800480A0
    sb v0, -0x87F(at)
.org 0x800480AC
    sb v0, -0x87E(at)
.org 0x800480B8
    sb v0, -0x87D(at)
.org 0x800480C4
    sb v0, -0x87B(at)

; Save list title: centred in 130 px from x 75. A wider one (20 letters) starts at 75, not under the portrait.
.org 0x800464FC
    nop
    move t9, zero
.org 0x8003B1E8
    jal movieLoad
.org 0x8003B6D0
    jal movieDraw
.close

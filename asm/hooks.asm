; Doki Majo Plus (NDS) English engine hooks
; Loaded into Main RAM at 0x0220E2A0 as resident Autoload Block #3.
; Assembled with tools/armips/armips.exe.
;
; Verified ARM9 symbols (docs/re/font.md, docs/re/rom_map.md):
;   0x021802DC = g_MainTextCanvas (NNSG2dTextCanvas: +4 = font, +8 = hSpace)
;   0x020D0AD4 = NNS_G2dFontCalcStringWidth(font, hSpace, str, pNextLine)
;   0x020D0A40 = NNS_G2dFontFindGlyphIndex(font, code)
;   0x020D0A88 = NNS_G2dFontGetCharWidthFromIndex(font, glyphIndex)
;   0x02028514 = literal pool slot holding backup-init message string pointer

.nds
.arm
.create OUT_BIN, 0x0220E2A0

MAIN_TEXT_CANVAS equ 0x021802DC
FN_CALC_STR_W    equ 0x020D0AD4
FN_FIND_GLYPH    equ 0x020D0A40
FN_GET_CHAR_W    equ 0x020D0A88
INIT_STR_LIT     equ 0x02028514

; ---------------------------------------------------------------------------
; Helper: glyph_advance(r0 = char_code) -> r0 = charW + hSpace in pixels
; Uses live NNSG2dFont from g_MainTextCanvas (+4=font, +8=hSpace).
; Preserves r1..r11.
; ---------------------------------------------------------------------------
hook_glyph_advance:
    stmfd   sp!, {r1-r5, r12, lr}
    mov     r1, r0
    ldr     r4, =MAIN_TEXT_CANVAS
    ldr     r5, [r4, #4]            ; NNSG2dFont*
    cmp     r5, #0
    beq     @@ga_fallback
    mov     r0, r5
    bl      FN_FIND_GLYPH           ; r0 = glyph index (0xFFFF if missing)
    ldr     r2, =0x0000FFFF
    cmp     r0, r2
    ldreq   r2, [r5]
    ldreqh  r0, [r2, #2]            ; alt glyph index
    mov     r1, r0
    mov     r0, r5
    bl      FN_GET_CHAR_W           ; r0 = NNSG2dCharWidths*
    ldrsb   r0, [r0, #2]            ; charW
    ldr     r1, [r4, #8]            ; hSpace
    add     r0, r0, r1
    ldmfd   sp!, {r1-r5, r12, pc}
@@ga_fallback:
    mov     r0, #6
    ldmfd   sp!, {r1-r5, r12, pc}

; ---------------------------------------------------------------------------
; 1. Dialogue typewriter 1-byte ASCII + 2-byte Shift-JIS hook
;    Entered via `b hook_typewriter_char` at 0x02053FA0.
;    On entry: r10 (sl) = CMsgWindow*, r0 = src_pos ([r10 + 0x668]).
;    Accumulates EXACT pixel width into [r10 + 0x8D2] and [r10 + 0x8CE] so
;    both Novel incremental draw (0x0205422C) and Novel wait-arrow (0x02054558)
;    position every proportional English glyph & cursor pixel-perfectly.
;    Returns via original epilogue `ldmfd sp!, {r3-r11, pc}`.
; ---------------------------------------------------------------------------
hook_typewriter_char:
    add     r4, r10, #4
    add     r4, r4, r0              ; r4 = &src_buf[src_pos]
    ldrb    r3, [r4]                ; unsigned lead byte
    cmp     r3, #0
    ldmeqfd sp!, {r3-r11, pc}

    ; Check Shift-JIS 2-byte lead: (0x81..0x9F) or (0xE0..0xFC)
    mov     r8, #0                  ; r8 = is_sjis (0=ASCII, 1=SJIS)
    mov     r2, #1                  ; r2 = byte step (1 or 2)
    sub     r1, r3, #0x81
    cmp     r1, #(0x9F - 0x81)
    movls   r8, #1
    movls   r2, #2
    sub     r1, r3, #0xE0
    cmp     r1, #(0xFC - 0xE0)
    movls   r8, #1
    movls   r2, #2

    ; If 1-byte ASCII and next byte is also printable ASCII (0x20..0x7E),
    ; advance 2 ASCII bytes per tick so English types at Japanese visual speed.
    ldr     r1, [r10, #0x65C]       ; total_len
    cmp     r8, #0
    bne     @@chk_bound
    add     r5, r0, #1
    cmp     r5, r1
    bhs     @@chk_bound
    ldrb    r6, [r4, #1]
    sub     r7, r6, #0x20
    cmp     r7, #(0x7E - 0x20)
    movls   r2, #2

@@chk_bound:
    add     r5, r0, r2
    cmp     r5, r1
    movhi   r2, #1
    movhi   r8, #0

    ; Compute exact pixel advance r9 for the 1 or 2 bytes copied this tick
    stmfd   sp!, {r0, r2, r3}
    cmp     r8, #0
    beq     @@px_ascii
    ; 1 Shift-JIS glyph: code = (b0 << 8) | b1
    ldrb    r1, [r4, #1]
    orr     r0, r1, r3, lsl #8
    bl      hook_glyph_advance
    mov     r9, r0
    b       @@px_done
@@px_ascii:
    mov     r0, r3
    bl      hook_glyph_advance
    mov     r9, r0
    cmp     r2, #2
    bne     @@px_done
    ldrb    r0, [r4, #1]
    bl      hook_glyph_advance
    add     r9, r9, r0
@@px_done:
    ldmfd   sp!, {r0, r2, r3}

    ; Copy step bytes into current line buffer r10 + 0x697 + (line_idx - 1) * 0x38
    ldrb    r5, [r10, #0x8C7]       ; 1-based line count
    cmp     r5, #0
    subgt   r5, r5, #1
    cmp     r5, #10                 ; 10 line buffers max (0..9)
    bhs     @@skip_linebuf

    ldrb    r6, [r10, #0x8C8]       ; line_buf_pos
    add     r7, r6, r2
    cmp     r7, #0x37               ; preserve trailing NUL at +0x37
    bhi     @@skip_linebuf

    add     r1, r10, #0x97
    add     r1, r1, #0x600          ; r1 = r10 + 0x697
    mov     r12, #0x38
    mla     r1, r5, r12, r1
    add     r1, r1, r6              ; dst = line_buf + line_buf_pos
    strb    r3, [r1]
    cmp     r2, #2
    ldreqb  r3, [r4, #1]
    streqb  r3, [r1, #1]
    strb    r7, [r10, #0x8C8]

@@skip_linebuf:
    add     r0, r0, r2
    str     r0, [r10, #0x668]       ; src_pos += step

    ; Accumulate exact pixel width into [r10 + 0x8D2] and [r10 + 0x8CE]
    add     r0, r10, #0x800
    ldrsh   r1, [r0, #0xD2]
    add     r1, r1, r9
    strh    r1, [r0, #0xD2]
    ldrsh   r1, [r0, #0xCE]
    add     r1, r1, r9
    strh    r1, [r0, #0xCE]
    ldmfd   sp!, {r3-r11, pc}

; ---------------------------------------------------------------------------
; Helper: pixel_width(r0 = const char *str) -> r0 = width in pixels
; Calls NNS_G2dFontCalcStringWidth using main screen TextCanvas font & hSpace.
; Preserves r1..r11.
; ---------------------------------------------------------------------------
hook_pixel_width:
    stmfd   sp!, {r1-r4, r12, lr}
    mov     r2, r0
    ldr     r4, =MAIN_TEXT_CANVAS
    ldr     r0, [r4, #4]            ; font
    cmp     r0, #0
    beq     @@pw_zero
    ldr     r1, [r4, #8]            ; hSpace
    mov     r3, #0                  ; pNextLine = NULL
    bl      FN_CALC_STR_W
    ldmfd   sp!, {r1-r4, r12, pc}
@@pw_zero:
    mov     r0, #0
    ldmfd   sp!, {r1-r4, r12, pc}

; ---------------------------------------------------------------------------
; 2. Centered text half-pixel-width helper
;    Used at 0x02027E30 (popup box) and 0x02153828 (Free Sweet reset prompt).
;    Input: r0 = const char *str. Output: r0 = pixel_width(str) >> 1.
;    Preserves r1..r11 (incl. r2, r3, r4, r12).
; ---------------------------------------------------------------------------
hook_half_pixel_width:
    stmfd   sp!, {lr}
    bl      hook_pixel_width
    mov     r0, r0, lsr #1
    ldmfd   sp!, {pc}

; ---------------------------------------------------------------------------
; 3. Save / Load animated dots X position (0x0202338C, 0x0202362C)
;    Input: r0 = start X (0x4A), r2 = string ptr. Sets r10 = r0 + width(r2) + 1.
;    Preserves r0..r3.
; ---------------------------------------------------------------------------
hook_sl_from_r0_r2:
    stmfd   sp!, {r0, lr}
    mov     r0, r2
    bl      hook_pixel_width
    mov     r10, r0
    ldmfd   sp!, {r0, lr}
    add     r10, r10, r0
    add     r10, r10, #1
    bx      lr

; ---------------------------------------------------------------------------
; 4. Backup-init animated dots X position (0x020284BC)
;    Sets r9 = 0x0E + width(*(const char**)0x02028514) + 1.
;    Restores Z flag from r8 (cmp r8, #0) because 0x020284C4 branches on eq.
; ---------------------------------------------------------------------------
hook_init_dots_sb:
    stmfd   sp!, {r0, lr}
    ldr     r0, =INIT_STR_LIT
    ldr     r0, [r0]
    bl      hook_pixel_width
    add     r9, r0, #0x0F
    cmp     r8, #0
    ldmfd   sp!, {r0, pc}

; ---------------------------------------------------------------------------
; 5. VWF line centering for {xoff:XX} (1B 1F 1B <n>) in Novel & Dialogue modes
;    Entered via `b hook_xoff_center` at 0x020542F0 inside TagProcessor (0x020542A4).
;    On entry: r4 = CMsgWindow*, r5 = TagParam* ([r5+0x14]=cursor X),
;              r1 = ptr to <n> byte inside line buffer, r0 = signed byte n.
;    When at line start ([r5+0x14] <= 24) and n > 0x0B (a centering indent),
;    measures the exact VWF pixel width of the line text at r1+1 (stopping at
;    NUL, {br}, or another {xoff}) and centers it around x=128. Otherwise falls
;    back to the original (n - 11) * 6 shift. Returns via original epilogue
;    `ldmfd sp!, {r3, r4, r5, pc}` (matching 0x02054328).
; ---------------------------------------------------------------------------
hook_xoff_center:
    stmfd   sp!, {r1-r3, r6-r9, r12, lr}
    ldr     r6, [r5, #0x14]         ; current cursor X
    cmp     r6, #24
    bgt     @@xoff_orig
    cmp     r0, #0x0B
    ble     @@xoff_orig

    ; Measure VWF pixel width of line starting at r7 = r1 + 1.
    ; In Novel incremental mode ([r4 + 0x8D9] == 0), line_buf only holds the 1-2 chars
    ; typed on this tick; once NUL is reached, continue measuring the rest of the line
    ; directly from src_buf at r4 + 4 + [r4 + 0x668] until NUL / {br} / {xoff}.
    add     r7, r1, #1
    mov     r8, #0                  ; total pixel width
    ldrb    r2, [r4, #0x8D9]
    cmp     r2, #0
    moveq   r12, #1                 ; r12 = 1 if we may continue into src_buf once at NUL
    movne   r12, #0
@@xoff_loop:
    ldrb    r3, [r7]
    cmp     r3, #0
    bne     @@xoff_not_nul
    cmp     r12, #0
    beq     @@xoff_done
    mov     r12, #0
    ldr     r2, [r4, #0x668]
    add     r7, r4, #4
    add     r7, r7, r2
    b       @@xoff_loop
@@xoff_not_nul:
    cmp     r3, #0x1B
    bne     @@xoff_char
    ldrb    r2, [r7, #1]
    cmp     r2, #0x01               ; {br} -> end of line
    beq     @@xoff_done
    cmp     r2, #0x1F               ; another {xoff} -> stop measuring
    beq     @@xoff_done
    cmp     r2, #0x14               ; {spd:XX} -> 4 bytes, 0 px
    addeq   r7, r7, #4
    beq     @@xoff_loop
    sub     r9, r2, #0x15
    cmp     r9, #2                  ; {icon0..2} -> 2 bytes, 12 px
    addls   r8, r8, #12
    add     r7, r7, #2              ; color codes & icons are 2 bytes
    b       @@xoff_loop

@@xoff_char:
    ; Check Shift-JIS 2-byte lead: 0x81..0x9F or 0xE0..0xFC
    mov     r9, #0
    sub     r2, r3, #0x81
    cmp     r2, #(0x9F - 0x81)
    movls   r9, #1
    sub     r2, r3, #0xE0
    cmp     r2, #(0xFC - 0xE0)
    movls   r9, #1
    cmp     r9, #0
    beq     @@xoff_ascii
    ldrb    r2, [r7, #1]
    orr     r0, r2, r3, lsl #8
    bl      hook_glyph_advance
    add     r8, r8, r0
    add     r7, r7, #2
    b       @@xoff_loop

@@xoff_ascii:
    mov     r0, r3
    bl      hook_glyph_advance
    add     r8, r8, r0
    add     r7, r7, #1
    b       @@xoff_loop

@@xoff_done:
    rsb     r0, r8, #256            ; 256 - total_w
    mov     r0, r0, asr #1          ; target_x = (256 - total_w) / 2
    subs    r0, r0, r6              ; delta = target_x - cur_x
    movlt   r0, #0                  ; never shift left past line start
    b       @@xoff_apply

@@xoff_orig:
    sub     r0, r0, #0x0B
    mov     r1, #6
    mul     r0, r1, r0              ; (n - 11) * 6

@@xoff_apply:
    ldr     r2, [r4, #0x688]
    add     r2, r2, r0
    str     r2, [r4, #0x688]
    add     r6, r6, r0
    str     r6, [r5, #0x14]
    mov     r1, #0
    str     r1, [r4, #0x684]
    ldmfd   sp!, {r1-r3, r6-r9, r12, lr}
    ldmfd   sp!, {r3, r4, r5, pc}

.pool
.align 32
HOOK_END:
.close

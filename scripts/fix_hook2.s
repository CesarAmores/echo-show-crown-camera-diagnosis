	.syntax unified
	.thumb
	.text
	.global fix_hook2
	.thumb_func
fix_hook2:
	mov  r0, r7
	ldr  r1, vtable_lit
	add  r1, pc
	str  r1, [r0]
	ldr  r1, buf_error_lit
	add  r1, pc
	str  r1, [r0, #4]
	ldr  r1, buf_handle_lit
	add  r1, pc
	str  r1, [r0, #8]
	str  r0, [r0, #12]
	blx  r4
	ldr  r0, jumpback2_lit
	add  r0, pc
	bx   r0
	.align 2
vtable_lit:
	.word 0
buf_error_lit:
	.word 0
buf_handle_lit:
	.word 0
jumpback2_lit:
	.word 0

	.syntax unified
	.thumb
	.text
	.global cave_start
	.thumb_func
cave_start:
	cmp  r3, #0
	bne  skip_fix
	ldr  r0, buf_lit
	add  r0, pc
	ldr  r1, shi_base_lit
	add  r1, pc
	push {r0, r1, r2, lr}
	mov  r0, r1
	ldr  r2, init_lit
	add  r2, pc
	blx  r2
	pop  {r0, r1, r2, lr}
	adds r1, r1, #8
	ldr  r1, [r1]
	str  r1, [r0, #0x8c]
	mov  r3, r0
skip_fix:
	ldr  r0, jumpback_lit
	add  r0, pc
	bx   r0
	.align 2
buf_lit:
	.word 0
shi_base_lit:
	.word 0
init_lit:
	.word 0
jumpback_lit:
	.word 0

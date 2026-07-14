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
	push {r4, r5, r6, lr}
	mov  r4, r0
	mov  r5, r1

	mov  r0, r5
	ldr  r2, mutex_lock_got_lit
	add  r2, pc
	ldr  r2, [r2]
	blx  r2

	movs r6, #6
retry_loop:
	mov  r0, r5
	ldr  r2, init_lit
	add  r2, pc
	blx  r2
	ldr  r1, [r5, #8]
	cmp  r1, #0
	bne  retry_done
	subs r6, r6, #1
	beq  retry_done
	ldr  r2, spin_count_lit
spin_loop:
	subs r2, r2, #1
	bne  spin_loop
	b    retry_loop
retry_done:
	mov  r6, r1
	mov  r0, r5
	ldr  r2, mutex_unlock_got_lit
	add  r2, pc
	ldr  r2, [r2]
	blx  r2
	mov  r1, r6

	mov  r0, r4
	str  r1, [r0, #0x8c]
	mov  r3, r0
	pop  {r4, r5, r6, lr}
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
spin_count_lit:
	.word 500000
jumpback_lit:
	.word 0
mutex_lock_got_lit:
	.word 0
mutex_unlock_got_lit:
	.word 0

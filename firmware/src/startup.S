/* Offline candidate only. No guarantee before application entry.
 * .init3 follows AVR CRT .init2 (r1=0, internal stack), before .data copying.
 * No stack, RAM data, calls, branches, or return; fall through to .init4.
 * Register semantics: Microchip DS40002211A sections 9.4, 13.4, 20.8, 28.6.
 */
#include <avr/io.h>
#if !defined(__AVR_ATmega2560__) || F_CPU != 16000000UL
#error "Only ATmega2560 at 16 MHz is supported"
#endif

.section .init3,"ax",@progbits
.global frikkbot_early_guard
.type frikkbot_early_guard, @function
frikkbot_early_guard:
    cli
    /* Clear reset flags before the watchdog disable timed sequence. */
    out _SFR_IO_ADDR(MCUSR), r1
    wdr
    ldi r24, (1 << WDCE) | (1 << WDE)
    sts _SFR_MEM_ADDR(WDTCSR), r24
    sts _SFR_MEM_ADDR(WDTCSR), r1

    /* Preload every active-low enable HIGH before touching step latches. */
    sbi _SFR_IO_ADDR(PORTD), PD7
    sbi _SFR_IO_ADDR(DDRD), DDD7
    sbi _SFR_IO_ADDR(PORTF), PF2
    sbi _SFR_IO_ADDR(DDRF), DDF2
    lds r24, _SFR_MEM_ADDR(PORTK)
    ori r24, (1 << PK0)
    sts _SFR_MEM_ADDR(PORTK), r24
    lds r24, _SFR_MEM_ADDR(DDRK)
    ori r24, (1 << DDK0)
    sts _SFR_MEM_ADDR(DDRK), r24
    sbi _SFR_IO_ADDR(PORTA), PA2
    sbi _SFR_IO_ADDR(DDRA), DDA2
    sbi _SFR_IO_ADDR(PORTC), PC7
    sbi _SFR_IO_ADDR(DDRC), DDC7

    /* Preload step LOW latches. Output direction waits until mux release. */
    cbi _SFR_IO_ADDR(PORTF), PF0
    cbi _SFR_IO_ADDR(PORTF), PF6
    lds r24, _SFR_MEM_ADDR(PORTL)
    andi r24, 0xF7
    sts _SFR_MEM_ADDR(PORTL), r24
    cbi _SFR_IO_ADDR(PORTA), PA4
    cbi _SFR_IO_ADDR(PORTC), PC1

    /* Four MOSFET latches LOW; don't expose inherited PWM by setting DDR yet. */
    lds r24, _SFR_MEM_ADDR(PORTH)
    andi r24, 0x8F
    sts _SFR_MEM_ADDR(PORTH), r24
    cbi _SFR_IO_ADDR(PORTB), PB4

    /* Input/pullup requests prepared before clearing global PUD. */
    cbi _SFR_IO_ADDR(DDRE), DDE5
    sbi _SFR_IO_ADDR(PORTE), PE5
    cbi _SFR_IO_ADDR(DDRD), DDD2
    sbi _SFR_IO_ADDR(PORTD), PD2

    /* Clear SRE BEFORE XMM: otherwise clearing XMM could reclaim Port C
     * for XMEM and transiently override E1 EN/STEP. XMBK is independent. */
    sts _SFR_MEM_ADDR(XMCRA), r1
    sts _SFR_MEM_ADDR(XMCRB), r1

    /* Preserve IVSEL; clear IVCE/PUD; JTD=1 twice in adjacent one-cycle OUTs. */
    in r24, _SFR_IO_ADDR(MCUCR)
    andi r24, (1 << IVSEL)
    ori r24, (1 << JTD)
    out _SFR_IO_ADDR(MCUCR), r24
    out _SFR_IO_ADDR(MCUCR), r24

    /* Release timer compare ownership only onto the prepared GPIO levels. */
    sts _SFR_MEM_ADDR(TCCR0A), r1
    sts _SFR_MEM_ADDR(TCCR0B), r1
    sts _SFR_MEM_ADDR(TCCR1A), r1
    sts _SFR_MEM_ADDR(TCCR1B), r1
    sts _SFR_MEM_ADDR(TCCR1C), r1
    /* Timer2 writes may be asynchronous/buffered. Switch to synchronous
     * first and rewrite ALL five registers per datasheet section 20.8.
     * Interrupts stay off; switching to synchronous needs no TOSC wait. */
    sts _SFR_MEM_ADDR(TIMSK2), r1
    sts _SFR_MEM_ADDR(ASSR), r1
    sts _SFR_MEM_ADDR(TCCR2A), r1
    sts _SFR_MEM_ADDR(TCCR2B), r1
    sts _SFR_MEM_ADDR(TCNT2), r1
    sts _SFR_MEM_ADDR(OCR2A), r1
    sts _SFR_MEM_ADDR(OCR2B), r1
    ldi r24, (1 << OCF2A) | (1 << OCF2B) | (1 << TOV2)
    out _SFR_IO_ADDR(TIFR2), r24
    sts _SFR_MEM_ADDR(TCCR3A), r1
    sts _SFR_MEM_ADDR(TCCR3B), r1
    sts _SFR_MEM_ADDR(TCCR3C), r1
    sts _SFR_MEM_ADDR(TCCR4A), r1
    sts _SFR_MEM_ADDR(TCCR4B), r1
    sts _SFR_MEM_ADDR(TCCR4C), r1
    sts _SFR_MEM_ADDR(TCCR5A), r1
    sts _SFR_MEM_ADDR(TCCR5B), r1
    sts _SFR_MEM_ADDR(TCCR5C), r1
    /* UART1 RX shares H input D19; only UART0 is re-enabled later. */
    sts _SFR_MEM_ADDR(UCSR0B), r1
    sts _SFR_MEM_ADDR(UCSR1B), r1
    sts _SFR_MEM_ADDR(UCSR2B), r1
    sts _SFR_MEM_ADDR(UCSR3B), r1
    /* Only now may output directions expose the LOW GPIO latches. */
    sbi _SFR_IO_ADDR(DDRF), DDF0
    sbi _SFR_IO_ADDR(DDRF), DDF6
    lds r24, _SFR_MEM_ADDR(DDRL)
    ori r24, (1 << DDL3)
    sts _SFR_MEM_ADDR(DDRL), r24
    sbi _SFR_IO_ADDR(DDRA), DDA4
    sbi _SFR_IO_ADDR(DDRC), DDC1
    lds r24, _SFR_MEM_ADDR(DDRH)
    ori r24, (1 << DDH4) | (1 << DDH5) | (1 << DDH6)
    sts _SFR_MEM_ADDR(DDRH), r24
    sbi _SFR_IO_ADDR(DDRB), DDB4
.size frikkbot_early_guard, .-frikkbot_early_guard

#include <string.h>
#include "pico/stdlib.h"
#include "hardware/clocks.h"
#include "hardware/dma.h"
#include "hardware/pio.h"
#include "hardware/structs/powman.h"
#include "tusb.h"
#include "audio.h"
#include "pdm.pio.h"

#if !PICO_PIO_USE_GPIO_BASE || PICO_RP2350A
#error This program requires the INDEX RP2350B board with an external 1.1 V supply.
#endif

enum { DATA = 32, CLK = 34, PTT_N = 35, SM = 0, STEER_US = 0 };
static audio_t audio;
// Each DMA channel wraps inside its own buffer even if the CPU misses a deadline.
enum { RING_BITS = 9 };
static uint32_t pdm[2][PDM_WORDS] __attribute__((aligned(1u << RING_BITS)));
_Static_assert(sizeof pdm[0] == (1u << RING_BITS), "DMA ring size");
static unsigned dma[2], next_block, offset, discard;
static volatile bool released;
static bool streaming, running;

static void release_irq(uint pin, uint32_t events) {
    (void)pin;
    (void)events;
    released = true;
}

static bool pressed(void) {
    return running && streaming && !released && !gpio_get(PTT_N);
}

static void mute(void) {
    audio_reset(&audio);
    // Exclude the current partial DMA block plus the next whole millisecond.
    if (discard < 2)
        discard = 2;
}

static void configure(void) {
    // U18 supplies DVDD. Never select low-power VREG mode on this board.
    hw_set_bits(&powman_hw->vreg_ctrl, POWMAN_PASSWORD_BITS | POWMAN_VREG_CTRL_UNLOCK_BITS);
    absolute_time_t deadline = make_timeout_time_ms(2);
    while (powman_hw->vreg & POWMAN_VREG_UPDATE_IN_PROGRESS_BITS) {
        if (time_reached(deadline))
            panic("VREG busy");
    }
    hw_set_bits(&powman_hw->vreg, POWMAN_PASSWORD_BITS | POWMAN_VREG_HIZ_BITS);
    set_sys_clock_khz(128000, true);

    // Keep the motor in standby and both flag controls inactive.
    const uint inactive[] = {15, 28, 29};
    for (unsigned i = 0; i < TU_ARRAY_SIZE(inactive); ++i) {
        gpio_init(inactive[i]);
        gpio_put(inactive[i], 0);
        gpio_set_dir(inactive[i], GPIO_OUT);
    }
    gpio_init(PTT_N);
    gpio_pull_up(PTT_N);
    gpio_set_irq_enabled_with_callback(PTT_N, GPIO_IRQ_EDGE_RISE, true, release_irq);

    // SDK calls take absolute GPIO numbers even with a nonzero GPIOBASE.
    if (pio_set_gpio_base(pio0, 16) != PICO_OK)
        panic("PIO base");
    pio_sm_claim(pio0, SM);
    offset = pio_add_program(pio0, &pdm_program);
    for (uint pin = DATA; pin <= CLK; ++pin)
        pio_gpio_init(pio0, pin);
    pio_sm_config c = pdm_program_get_default_config(offset);
    sm_config_set_in_pins(&c, DATA);
    sm_config_set_sideset_pins(&c, CLK);
    sm_config_set_in_shift(&c, true, true, 32);
    sm_config_set_fifo_join(&c, PIO_FIFO_JOIN_RX);
    sm_config_set_clkdiv(&c, 7.8125f); // 128 MHz / 7.8125 / 8 = 2.048 MHz
    if (pio_sm_init(pio0, SM, offset, &c) != PICO_OK)
        panic("PIO pins");
    pio_sm_set_consecutive_pindirs(pio0, SM, CLK, 1, true);
    for (unsigned i = 0; i < 2; ++i)
        dma[i] = dma_claim_unused_channel(true);
}

static void stop_capture(void) {
    running = false;
    pio_sm_set_enabled(pio0, SM, false);
    pio_sm_exec(pio0, SM, pio_encode_nop() | pio_encode_sideset(1, 0));
    // RP2350-E5: both channels must be disabled before either is aborted.
    for (unsigned i = 0; i < 2; ++i)
        hw_clear_bits(&dma_hw->ch[dma[i]].al1_ctrl, DMA_CH0_CTRL_TRIG_EN_BITS);
    dma_hw->abort = (1u << dma[0]) | (1u << dma[1]);
    absolute_time_t deadline = make_timeout_time_ms(2);
    while (dma_channel_is_busy(dma[0]) || dma_channel_is_busy(dma[1])) {
        if (time_reached(deadline))
            panic("DMA abort");
    }
    pio_sm_clear_fifos(pio0, SM);
    memset(pdm, 0, sizeof pdm);
    audio_reset(&audio);
}

static void start_capture(void) {
    pio_sm_restart(pio0, SM);
    pio_sm_exec(pio0, SM, pio_encode_jmp(offset));
    next_block = 0;
    // MSM261DGT003 DS-042 p. 3. Budget 20 ms power-up, 10 ms mode change
    // and 200 us wake-up, rounded up to whole 1 ms DMA blocks.
    discard = 31;
    for (unsigned i = 0; i < 2; ++i) {
        dma_channel_config c = dma_channel_get_default_config(dma[i]);
        channel_config_set_read_increment(&c, false);
        channel_config_set_write_increment(&c, true);
        channel_config_set_ring(&c, true, RING_BITS);
        channel_config_set_dreq(&c, pio_get_dreq(pio0, SM, false));
        channel_config_set_chain_to(&c, dma[i ^ 1]);
        dma_channel_configure(dma[i], &c, pdm[i], &pio0->rxf[SM], PDM_WORDS, false);
        dma_hw->intr = 1u << dma[i];
    }
    dma_channel_start(dma[0]);
    pio_sm_set_enabled(pio0, SM, true);
    running = true;
}

static void poll_capture(void) {
    uint i = next_block;
    if (!(dma_hw->intr & (1u << dma[i])))
        return;
    dma_hw->intr = 1u << dma[i];
    bool recording = pressed() && !discard;
    uint32_t block[PDM_WORDS];
    if (recording)
        memcpy(block, pdm[i], sizeof block);
    if (dma_hw->intr & (1u << dma[i ^ 1])) {
        // A late poll means the copy may straddle frames. Resync without
        // stopping the microphone clock or ever waiting for a channel.
        dma_hw->intr = (1u << dma[0]) | (1u << dma[1]);
        next_block = dma_channel_is_busy(dma[1]) ? 1 : 0;
        mute();
        return;
    }
    memset(pdm[i], 0, sizeof pdm[i]);
    next_block ^= 1;
    if (discard)
        --discard;
    if (!pressed())
        mute();
    else if (recording)
        audio_push(&audio, block, true, STEER_US);
}

// All TinyUSB callbacks run in the polling thread, never the PTT ISR.
bool tud_audio_set_itf_cb(uint8_t port, const tusb_control_request_t *r) {
    (void)port;
    if (r->wIndex == 1) {
        streaming = (r->wValue == 1);
        mute();
    }
    return true;
}

void tud_mount_cb(void) {
    streaming = false;
}
void tud_umount_cb(void) {
    streaming = false;
}

bool tud_audio_tx_done_pre_load_cb(uint8_t port, uint8_t function, uint8_t ep, uint8_t alt) {
    (void)port;
    (void)function;
    (void)ep;
    (void)alt;
    int16_t packet[MAX_PACKET];
    unsigned n = audio_packet(&audio, pressed(), packet);
    if (!pressed())
        memset(packet, 0, sizeof packet);
    return tud_audio_write(packet, 2 * n) == 2 * n;
}

int main(void) {
    configure();
    tusb_rhport_init_t dev = {.role = TUSB_ROLE_DEVICE, .speed = TUSB_SPEED_FULL};
    if (!tusb_init(0, &dev))
        panic("USB");
    while (true) {
        tud_task_ext(0, false);
        if (released) {
            released = false;
            mute();
            if (tud_mounted())
                tud_audio_clear_ep_in_ff();
        }
        bool active = tud_ready(); // Keep the PDM clock alive at alternate setting 0.
        if (active && !running)
            start_capture();
        if (!active && running)
            stop_capture();
        if (running)
            poll_capture();
    }
}

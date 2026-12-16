// Host-only model: independent first-order sigma-delta sources feed the real DSP.
#include "audio.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static void source(uint32_t *pdm, double hz, double lag_us) {
    double error[2] = {0};
    memset(pdm, 0, PDM_WORDS * sizeof *pdm);
    for (unsigned i = 0; i < PDM_WORDS * 16; ++i) {
        for (unsigned ch = 0; ch < 2; ++ch) {
            double t = i / 2048000.0 - ch * lag_us / 1000000.0;
            error[ch] += 0.5 + 0.25 * sin(6.283185307179586 * hz * t);
            if (error[ch] >= 1) {
                error[ch] -= 1;
                pdm[i / 16] |= 1u << (2 * (i % 16) + ch);
            }
        }
    }
}

static double rms(double hz, double lag, int steer) {
    audio_t s = {0};
    uint32_t pdm[PDM_WORDS];
    int16_t out[MAX_PACKET];
    source(pdm, hz, lag);
    double energy = 0;
    for (int i = 0; i < 128; ++i) {
        audio_push(&s, pdm, true, steer);
        assert(audio_packet(&s, true, out) == PCM_MS);
        if (i >= 8)
            for (int j = 0; j < PCM_MS; ++j)
                energy += out[j] * out[j];
    }
    return sqrt(energy / (120 * PCM_MS));
}

static void muted(audio_t *s, bool pressed) {
    int16_t out[MAX_PACKET];
    assert(audio_packet(s, pressed, out) == PCM_MS);
    for (int i = 0; i < MAX_PACKET; ++i)
        assert(!out[i]);
    assert(!s->ready && !s->count && !s->warmup);
    for (size_t i = 0; i < sizeof *s; ++i)
        assert(((unsigned char *)s)[i] == 0);
}

int main(void) {
    double pass = rms(1000, 0, 0), stop = rms(11000, 0, 0);
    double null = rms(5000, 100, 0), aligned = rms(5000, 100, 100);
    printf("RMS counts  1 kHz %.1f  11 kHz %.1f  5 kHz offset %.1f  aligned %.1f\n", pass, stop,
           null, aligned);
    assert(pass > 5600 && pass < 6000 && stop < 20);
    assert(null < 20 && aligned > 5200 && rms(5000, -100, -100) > 5200);
    audio_t s = {0};
    uint32_t pdm[PDM_WORDS];
    int16_t out[MAX_PACKET];
    source(pdm, 1000, 0);
    for (int i = 0; i < 8; ++i)
        audio_push(&s, pdm, true, 0);
    assert(s.count == 64 && audio_packet(&s, true, out) == 17);
    muted(&s, false); // PTT release with queued PCM
    audio_push(&s, pdm, false, 0);
    muted(&s, true);
    for (unsigned bad = 0; bad < 4; ++bad) {
        source(pdm, 1000, 0);
        for (int i = 0; i < 6; ++i)
            audio_push(&s, pdm, true, 0);
        assert(s.count == 32);
        for (int i = 0; i < PDM_WORDS; ++i) {
            if (bad == 0)
                pdm[i] = 0; // both gates shut
            if (bad == 1)
                pdm[i] &= 0x55555555u; // outer stuck low
            if (bad == 2)
                pdm[i] |= 0x55555555u; // inner stuck high
            if (bad == 3)
                pdm[i] = 0xffffffffu;
        }
        audio_push(&s, pdm, true, 0);
        muted(&s, true);
    }
    puts("Beam, filtering, PTT release and stuck-line tests passed.");
}

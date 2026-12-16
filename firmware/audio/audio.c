#include "audio.h"
#include <string.h>

// 95-tap Blackman-windowed sinc, 6.4 kHz at 64 kHz. Q15 gain sums to 32768.
static const int16_t lowpass[] = {
    0,    0,    0,    1,    2,   2,    2,     0,     -4,    -10,  -12, -10,  0,    15,   30,   36,
    27,   0,    -38,  -73,  -85, -62,  0,     83,    154,   177,  125, 0,    -162, -298, -338, -237,
    0,    303,  557,  632,  445, 0,    -587,  -1102, -1295, -956, 0,   1488, 3253, 4924, 6120, 6554,
    6120, 4924, 3253, 1488, 0,   -956, -1295, -1102, -587,  0,    445, 632,  557,  303,  0,    -237,
    -338, -298, -162, 0,    125, 177,  154,   83,    0,     -62,  -85, -73,  -38,  0,    27,   36,
    30,   15,   0,    -10,  -12, -10,  -4,    0,     2,     2,    2,   1,    0,    0,    0};

void audio_reset(audio_t *s) {
    memset(s, 0, sizeof *s);
}

// CIC3 with factor 32. Unsigned arithmetic makes wraparound well-defined.
// The comb output spans [0, 32^3] before centering.
static inline int32_t cic(microphone_t *m, const uint32_t *pair, unsigned channel) {
    uint32_t a = m->integrator[0], b = m->integrator[1], c = m->integrator[2];
    for (unsigned w = 0; w < 2; ++w) {
        uint32_t x = pair[w] >> channel;
        for (unsigned bit = 0; bit < 16; ++bit, x >>= 2) {
            a += x & 1u;
            b += a;
            c += b;
        }
    }
    m->integrator[0] = a;
    m->integrator[1] = b;
    m->integrator[2] = c;
    for (unsigned i = 0; i < 3; ++i) {
        uint32_t now = c;
        c -= m->previous[i];
        m->previous[i] = now;
    }
    return (int32_t)c - 16384;
}

static int32_t delayed(const microphone_t *m, unsigned pos, unsigned delay) {
    // At 64 kHz one microsecond is 8/125 of a sample.
    unsigned index = pos - delay * 8 / 125;
    int32_t f = (int32_t)(delay * 8 % 125);
    return ((125 - f) * m->history[index & 15] + f * m->history[(index - 1) & 15]) / 125;
}

static bool both_toggling(const uint32_t *pdm) {
    uint32_t ones = 0, zeros = 0;
    for (unsigned i = 0; i < PDM_WORDS; ++i) {
        ones |= pdm[i];
        zeros |= ~pdm[i];
    }
    return (ones & 0x55555555u) && (zeros & 0x55555555u) && (ones & 0xaaaaaaaau) &&
           (zeros & 0xaaaaaaaau);
}

void audio_push(audio_t *s, const uint32_t pdm[PDM_WORDS], bool pressed, int delay_us) {
    // A disconnected or physically gated PDM line is not a negative full-scale sample.
    if (!pressed || !both_toggling(pdm) || delay_us < -117 || delay_us > 117 ||
        s->count > 128 - PCM_MS) {
        audio_reset(s);
        return;
    }
    if (s->warmup < 5)
        ++s->warmup;
    for (unsigned i = 0; i < PDM_WORDS; i += 2) {
        unsigned pos = s->cursor++;
        int32_t sum = 0;
        for (unsigned ch = 0; ch < 2; ++ch) {
            microphone_t *m = &s->mic[ch];
            m->history[pos & 15] = cic(m, pdm + i, ch);
            int delay = ch ? -delay_us : delay_us;
            sum += delayed(m, pos, delay > 0 ? (unsigned)delay : 0);
        }
        s->beam[pos & 127] = sum;
        if ((pos & 3) != 3 || s->warmup < 5)
            continue;
        int64_t acc = 0;
        for (unsigned k = 0; k < sizeof lowpass / sizeof lowpass[0]; ++k)
            acc += (int64_t)lowpass[k] * s->beam[(pos - k) & 127];
        // Divide by two for the beam average. Leave 6 dB for transients.
        s->pcm[(s->read + s->count) & 127] = (int16_t)(acc / 65536);
        ++s->count;
    }
}

unsigned audio_packet(audio_t *s, bool pressed, int16_t out[MAX_PACKET]) {
    memset(out, 0, MAX_PACKET * sizeof *out);
    if (!pressed)
        audio_reset(s);
    if (!s->ready && s->count >= 2 * PCM_MS)
        s->ready = true;
    if (!s->ready || s->count < 15) {
        s->ready = false;
        return PCM_MS;
    }
    // Asynchronous USB: trim each packet by at most one sample for clock drift.
    unsigned n = s->count > 48 ? 17 : s->count < 24 ? 15 : PCM_MS;
    for (unsigned i = 0; i < n; ++i)
        out[i] = s->pcm[s->read++ & 127];
    s->count -= n;
    return n;
}

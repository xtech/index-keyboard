#pragma once
#include <stdbool.h>
#include <stdint.h>

enum { PDM_WORDS = 128, PCM_MS = 16, MAX_PACKET = 17 };
typedef struct {
    uint32_t integrator[3], previous[3];
    int32_t history[16];
} microphone_t;

typedef struct {
    microphone_t mic[2];
    int32_t beam[128];
    int16_t pcm[128];
    unsigned cursor, read, count, warmup;
    bool ready;
} audio_t;

// A positive steering delay retards the inner (GP32) microphone.
void audio_reset(audio_t *s);
void audio_push(audio_t *s, const uint32_t pdm[PDM_WORDS], bool pressed, int delay_us);
unsigned audio_packet(audio_t *s, bool pressed, int16_t out[MAX_PACKET]);

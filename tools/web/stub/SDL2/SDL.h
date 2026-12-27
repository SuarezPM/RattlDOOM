/* What audio.h needs of SDL when a browser is the sound card: the types. Nothing opens a device. */
#pragma once
#include <stdint.h>
typedef uint8_t Uint8; typedef uint32_t SDL_AudioDeviceID;
typedef struct { int freq, format, channels, samples; void (*callback)(void *, Uint8 *, int); } SDL_AudioSpec;
#define AUDIO_F32SYS 0
#define SDL_OpenAudioDevice(a, b, c, d, e) ((void)(c), 0u)
#define SDL_PauseAudioDevice(a, b) ((void)0)

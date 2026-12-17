# INDEX right microphone bench example

This standalone image presents one 16 kHz, signed 16-bit mono USB Audio Class 2 microphone. It targets the **INDEX right RP2350B board with an external 1.1 V core regulator**. It does not scan keys, implement HID, negotiate PD, communicate over the split cable or operate the display, dial or flags. The example uses development USB IDs `cafe:235b` and the product string `INDEX PTT mic - DEV ONLY`. Obtain assigned IDs before distribution.

## Build and test

Run `make check-audio` from the repository root with a C11 compiler and the math library. It synthesizes two independent PDM streams and checks in-phase gain, high-frequency rejection, steering in both directions, release with queued PCM and stuck data lines. Without Make, run the same steps directly.

```sh
mkdir -p build/audio
cc -std=c11 -O2 -Wall -Wextra -Werror firmware/audio/audio.c firmware/audio/test.c -lm -o build/audio/test
build/audio/test
```

## Build the board image

Install CMake 3.18 or later, Ninja and the Arm GNU embedded toolchain (tested with 13.2.1). For a new checkout, fetch [Pico SDK 2.2.0](https://github.com/raspberrypi/pico-sdk/releases/tag/2.2.0) and [TinyUSB 0.18.0](https://github.com/hathach/tinyusb/releases/tag/0.18.0) once. If you have the SDK with TinyUSB installed under `lib/tinyusb`, set `PICO_SDK_PATH` to that SDK root and skip both clones.

```sh
export PICO_SDK_PATH="$PWD/build/audio/pico-sdk"
git clone --depth 1 --branch 2.2.0 https://github.com/raspberrypi/pico-sdk.git "$PICO_SDK_PATH"
git clone --depth 1 --branch 0.18.0 https://github.com/hathach/tinyusb.git "$PICO_SDK_PATH/lib/tinyusb"
```

Build from the same shell.

```sh
cmake -S firmware/audio -B build/audio/fw -G Ninja \
  -DPICO_SDK_PATH="$PICO_SDK_PATH" -DPICO_NO_PICOTOOL=1
cmake --build build/audio/fw
```

This produces `build/audio/fw/index_audio.elf` plus BIN and HEX files. It does not access a board. The board definition selects the 80-pin RP2350B, 4 MiB flash and slow generic SPI reads. The image unlocks the internal regulator and sets `VREG.HIZ = 1` for external DVDD per [RP2350 §6.3.7](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf#page=409). Never run this on a board powered by its internal core regulator. Keep the left half disconnected for the initial right-board test. Verify rail stability and current before USB operation. The USB descriptor requests 250 mA. Measure actual startup and suspend current separately.

## Signal path

| Right pin | Direction | Role |
| --- | --- | --- |
| GP32 | In | Inner MIC1 gated data |
| GP33 | In | Outer MIC2 gated data |
| GP34 | Out | Shared 2.048 MHz PDM clock |
| GP35 | In | Isolated push-to-talk sense, low while pressed |

Both [MSM261DGT003 microphones](https://dfimg.dfrobot.com/5d57611a3416442fa39bffca/wiki/d2c58ceeebf0ab6a527b0c37c0ef525e.pdf#page=7) have L/R grounded. Each drives its own lane within 50 ns of CLK falling and releases it after CLK rises. PIO0 uses GPIOBASE 16 and the SDK's absolute pin numbers. A 128 MHz system clock and divider 7.8125 give eight PIO cycles per PDM period at 50% nominal duty. PIO reads both lanes three cycles into the low phase, about 183 ns after CLK falls and 61 ns before CLK rises. Verify this timing at the pins, including gate and input synchronizer delays. Check both microphone clocks for 40–60% duty and rise and fall times no longer than 20 ns.

Sixteen sample pairs pack into a 32-bit word, earliest pair first in the least significant bits. Two chained DMA channels each write a bounded 512-byte ring, one millisecond per block. A missed deadline discards partial data and restarts the filter history without cycling the clock.

The clock starts after USB configuration and continues while awake, including streaming alternate setting zero and PTT release. It stops during suspend or loss of configuration. At each clock start or resume the code discards 31 one-millisecond blocks and sends silence if the host requests audio. This conservatively adds the [DS-042 limits](https://dfimg.dfrobot.com/5d57611a3416442fa39bffca/wiki/d2c58ceeebf0ab6a527b0c37c0ef525e.pdf#page=3) for power-up (20 ms from valid VDD), mode change (10 ms) and wake-up (200 µs). This wait does not delay USB enumeration or restart on each key press. GP43 and the MCU ADC are unused.

The physical switch enables the two hardware data paths independently of firmware. GP35 is input only. Release clears queued PCM and DSP state, drops the partial and following DMA blocks and substitutes zero PCM for future transfers. A packet already in the USB controller or host cannot be recalled. The clock stays running. An all-zero or all-one lane also invalidates a block. Four complete blocks warm up the filters before audio enters the queue. A nominal two-block queue allows the asynchronous endpoint to send 15, 16 or 17 samples per USB frame to track clock drift.

Each channel passes through a three-stage CIC decimator to 64 kHz. Fractional linear delay aligns the channels before averaging. A 95-tap FIR then low-pass filters and decimates by four. The 40 mm spacing gives about 117 µs maximum far-field delay at 343 m/s. Set `STEER_US` in `main.c` from −117 to +117. Zero aims perpendicular to the microphone baseline. Positive values delay the inner channel. This is a fixed beam, with spatial aliasing possible above about 4.3 kHz.

## Prototype checks

The host simulation and cross-build cannot establish physical microphone alignment, signal integrity, enumeration or worst-case DMA timing. On a prototype, inspect CLK, both data lanes and GP35 with a logic analyzer. Check silent packets at rest, during a stuck-line fault and after rapid release. Confirm channel order and steering with a known source, inspect recordings for dropouts and verify USB suspend and resume. Leave the motor and flag drivers inactive during these tests.

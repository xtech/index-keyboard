# Pip on the INDEX left LCD

[![Pip wearing headphones and tapping along to the beat](groove.gif)](index.html)

Open [index.html](index.html) directly in a browser. Pip runs offline, stores no typed text and renders the full **320 × 240** landscape image for the left HS32B01A LCD.

Press **Play** for *Midnight Loop*, an original four-bar groove synthesized at 108 BPM. **Open audio** plays a file from your device. Pip puts on headphones, rocks from side to side, flaps and sings along. The demo follows the audio clock. Local files use Web Audio to detect bass hits and estimate the beat, so tracks with a weak bass line or irregular rhythm can give a looser groove. All audio processing stays in this tab. The preview does not use a microphone or upload files.

Scroll over the panel, drag the dial or focus it and use the arrow keys to adjust preview volume. The physical dial sits on the right half. The orange player button pauses and resumes music. **Sleep** and **Pause** also stop playback. Use **Play** to resume. Reduced motion keeps the headphones and expressions with a still pose.

Type or hold **Type** to make Pip tap the split keyboard. Hold **Shift** for wide, starry eyes or Ctrl, Alt or Meta for a frown. Press **Enter** for a wink, **Space** for hearts, **Backspace** or **Delete** for a startled face and **Escape** for spinning eyes. The buttons below the player trigger the same reactions. **Layer** or F2 cycles BASE, NAV and FN.

Pip estimates WPM as four times the number of presses in the last three seconds, ignoring keyboard auto-repeat. At 72 WPM Pip smiles. With music off, Pip gets drowsy after 14.5 seconds of inactivity and falls asleep after 26 seconds.

## Follow a Linux music player

The standalone page reacts to its own audio. To follow another app instead, run the optional [desktop bridge](desktop.py) on Linux with Python 3 and PyGObject (`python3-gi` on Debian or Ubuntu).

```sh
python3 preview/desktop.py
```

Open the private `127.0.0.1` URL it prints. Leave **Follow desktop music** checked. Start a track in an MPRIS-compatible player. Pip puts on headphones when the player reports playback and takes them off when it pauses or stops. Browsers and video players can also report playback.

The bridge checks the session bus about every 0.8 seconds and uses the first playing source in bus-name order. It reads playback status and checks metadata for a tempo between 40 and 240 BPM. Only tempo or a stopped signal reaches the page. It captures no sound. If the track has no usable tempo, Pip grooves at 108 BPM. Desktop playback follows tempo without aligning to individual beats.

In this mode, the orange pause button stops Pip following the player. **Demo**, opening a file, **Pause** and **Sleep** also turn off following. The player on your desktop keeps running. The dial affects browser audio only. Recheck the box to reconnect. Press Ctrl+C in the terminal to stop the bridge.

## Event interface

The browser exposes these methods on `window.Pip`. The desktop bridge drives the browser preview only. The preview has no connection to the physical keyboard.

| Call | Effect |
| --- | --- |
| `tap(side, key)` | Count one press and move a wing. Use 0 for left, 1 for right or omit to alternate. An optional browser key name such as `'Enter'` or `' '` triggers an expression. |
| `point(dx, dy)` | Wake Pip on trackpad movement and glance toward horizontal travel. |
| `click(button)` | Wink on left (0, SW52), get dizzy on middle (1, SW54), or flinch on right (2, SW53). Pointer input leaves WPM alone. |
| `music(true, bpm)`, `music(false)` | Simulate external playback at 40–240 BPM, default 108. These events drive the display silently and stop any browser track. |
| `beat(strength)` | Align the dance to an external beat. Strength ranges from 0 to 1 and defaults to 1. |
| `modifier(name, down)` | Set a Boolean for `Shift`, `Control`, `Alt` or `Meta`. |
| `layer(n)` | Select BASE (0), NAV (1) or FN (2). |
| `volume(percent)` | Adjust the preview audio gain and show a meter for 1.72 seconds. Values clamp to 0–100. |
| `sleep(true)`, `sleep(false)` | Enter or leave sleep and clear recent taps. |
| `pause(bool)`, `state()` | Freeze the preview or read layer, sleeping, volume, mood, paused, playing, source and BPM. BPM is null for local files and stopped playback. |
| `snapshot()` | Copy the most recently drawn frame to a new `Uint8Array`. Inputs appear on the next animation tick. |

## Frame format

The [left display circuit](../keyboard/left/display.kicad_sch) uses J7 and SPI0. The preview draws each pixel in RGB565 before expanding it for the browser canvas. The [studio render](../case/assembly/studio.py) uses the same packed image for the panel’s 64.8 × 48.6 mm active area.

A snapshot contains **153,600 bytes**, with no header, padding or command bytes. Rows run from top to bottom and pixels from left to right. At offset `2 * (320 * y + x)`, the high byte is `RRRRRGGG` and the low byte is `GGGBBBBB`. Configure the ST7789 for the matching landscape orientation and pixel order. Check rotation and color order on a sample before using the exported data on hardware.

The browser targets 25 fps. Full frames at that rate require 30.72 Mbit/s of pixel data alone. A firmware implementation can queue changed rectangles or lower the refresh rate to keep key scanning responsive. See the [hardware notes](../docs/hardware.md) for the display connections and power sequence.

## Verify and export

From the repository root, run `node preview/check.cjs`. The test drives a simulated browser clock and audio graph. It checks frame cadence, RGB565 byte order, canvas pixels, input reactions, the synthesized loop and playback transitions without a display connected.

Run `python3 preview/test_desktop.py` to test the optional bridge with a simulated player and temporary local HTTP server. The test does not connect to your session bus.

To export the initial **Curious** frame and a repeatable **Grooving** frame 200 ms into the 108 BPM animation, run

```sh
mkdir -p build
PIP_FRAME=build/pip.bin PIP_MUSIC_FRAME=build/music.bin node preview/check.cjs
```

To reproduce the silent two-bar [animation](groove.gif) with FFmpeg, capture the RGB565 frames at 25 fps.

```sh
mkdir -p build
PIP_LOOP=build/groove.rgb565 node preview/check.cjs
ffmpeg -y -v error -f rawvideo -video_size 320x240 -pixel_format rgb565be -framerate 25 \
  -i build/groove.rgb565 -filter_complex 'split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=none' \
  -loop 0 preview/groove.gif
```

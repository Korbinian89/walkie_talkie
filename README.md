# walkie_talkie
Walkie Talkie Python3 Raspberry Pi

- Record audio and publish to MQTT broker
- Play received audio 
- Currently all self-created audio files are received and played due to testing purpose
- walkie_talkie.py works with button or voice activation
- Recording is automatically stopped after 3s of silence
- walkie_talkie_test_file.py just uploads, downloads and plays a pre-defined wav file

# Raspberry Pi model selection
Supported models (identifier -> board):
- `pi2` -> Raspberry Pi 2 Model B (default, original setup)
- `zero2w` -> Raspberry Pi Zero 2 W

Select the model via environment variable:
```
WALKIE_PI_MODEL=zero2w python3 walkie_talkie.py
```
or change `DEFAULT_PI_MODEL` in `hardware_config.py`. Print the wiring for a model with
`python3 hardware_config.py zero2w`.

Both boards use the same 40-pin header, so the wiring below is identical for both.
The I2S pins (GPIO18-21) are fixed by the SoC and enabled via config.txt, not by Python.
The model profile switches PTT/LED pins and how the I2S sound card is selected:
- `pi2`: search the sound card by name (voicehat / max98357a), fall back to device index 0
- `zero2w`: search the sound card by name, fall back to the default device

Raspberry Pi Zero 2 W notes:
- The 40-pin header is unpopulated on the Zero 2 W and needs soldering
- There is no analog audio jack, HDMI audio is the only other sound card. To make the I2S
  card the only one, optionally add `dtoverlay=vc4-kms-v3d,noaudio` (replace the existing
  `dtoverlay=vc4-kms-v3d` line)
- On Raspberry Pi OS Bookworm and newer the file is `/boot/firmware/config.txt` instead of
  `/boot/config.txt` (applies to the Pi 2 as well)

# Setup I2S Mono Amp and Speaker
Enable Adafruit MAX98357A amplifier in /boot/config.txt
- dtparam=i2s=on
- dtoverlay=max98357a
- #dtparam=audio=on // might lead to conflicts
-> When using Mono Amp with Mic together, switch to overlay dtoverlay=googlevoicehat-soundcard


PIN Layout (Pi 2 and Pi Zero 2 W)
- GPIO18 --> BCLK (PIN 12)
- GPIO19 --> LRC (PIN 35)
- GPIO21 --> DIN (PIN 40)
- 5V ------> VIN (PIN 2 or 4)
- GND -----> GND (e.g. PIN 6)
- SD (NOT Serial Data) on AMP to 5V or GND to enable right of left channel 

# Setup I2S Mono MEMS Micro
Enable MEMS Micro in /boot/config.txt
- dtparam=i2s=on
- dtoverlay=googlevoicehat-soundcard
- #dtparam=audio=on

dtoverlay=googlevoicehat-soundcard loads MAX as well so it can be used together with a microphone.
By default, only 48kHz is supported.

PIN Layout (Pi 2 and Pi Zero 2 W)
- 3V3 ----> VDD (PIN 1)
- GND ----> GND (PIN 9)
- GPIO18 -> SCK (PIN 12)
- GPIO19 -> WS (PIN 35)
- GPIO20 -> SD (PIN 38) (Serial Data)
- GND/3V3 on L/R (Left or Right Channel)

# Button and LED
- GPIO17 (PIN 11) -> PTT button to GND (internal pull-up)
- GPIO27 (PIN 13) -> status LED with resistor to GND


# Docs
[Adafruit-i2s-mems-rpi](https://learn.adafruit.com/adafruit-i2s-mems-microphone-breakout/raspberry-pi-wiring-test)

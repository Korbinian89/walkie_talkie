# walkie_talkie
Walkie Talkie Python3 Raspberry Pi

- Record audio and publish to MQTT broker
- Play received audio 
- Currently all self-created audio files are received and played due to testing purpose
- walkie_talkie.py works with button or voice activation
- Recording is automatically stopped after 3s of silence
- walkie_talkie_test_file.py just uploads, downloads and plays a pre-defined wav file

# Setup I2S Mono Amp and Speaker
Enable Adafruit MAX98357A amplifier in /boot/config.txt
- dtparam=i2s=on
- dtoverlay=max98357a
- #dtparam=audio=on // might lead to conflicts
-> When using Mono Amp with Mic together, switch to overlay dtoverlay=googlevoicehat-soundcard


PIN Layout
- GPIO18 --> BCLK
- GPIO19 --> LRC
- GPIO21 --> DIN
- 5V ------> VIN
- GND -----> GND
- SD (NOT Serial Data) on AMP to 5V or GND to enable right of left channel 

# Setup I2S Mono MEMS Micro
Enable MEMS Micro in /boot/config.txt
- dtparam=i2s=on
- dtoverlay=googlevoicehat-soundcard
- #dtparam=audio=on

dtoverlay=googlevoicehat-soundcard loads MAX as well so it can be used together with a microphone.
By default, only 48kHz is supported.

PIN Layout
- 3V3 ----> VDD (PIN 1)
- GND ----> GND (PIN 9)
- GPIO18 -> SCK (PIN 12)
- GPIO19 -> WS (PIN 35)
- GPIO20 -> SD (PIN 38) (Serial Data)
- GND/3V3 on L/R (Left or Right Channel)


# Docs
[Adafruit-i2s-mems-rpi](https://learn.adafruit.com/adafruit-i2s-mems-microphone-breakout/raspberry-pi-wiring-test)

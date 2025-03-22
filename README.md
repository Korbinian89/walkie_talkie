# walkie_talkie
Walkie Talkie Python3 Raspberry Pi

- Record audio and publish to MQTT broker
- Play received audio
- Currently only sample file is supported

# Setup I2S Mono Amp and Speaker
Enable Adafruit MAX98357A amplifier in /boot/config.txt
- dtparam=i2s=on
- dtoverlay=max98357a
- #dtparam=audio=on

PIN Layout
- GPIO18 --> BCLK
- GPIO19 --> LRC
- GPIO21 --> DIN
- 5V ------> VIN
- GND -----> GND
- SD on AMP to 5V or GND to enable right of left channel 
"""
Hardware-Profile für die unterstützten Raspberry-Pi-Modelle.

Modellauswahl (Priorität von oben nach unten):
  1. Umgebungsvariable WALKIE_PI_MODEL, z.B.
       WALKIE_PI_MODEL=zero2w python3 walkie_talkie.py
  2. DEFAULT_PI_MODEL in dieser Datei

Verfügbare Modell-Bezeichner: siehe PROFILES ("pi2", "zero2w").

Wichtig: Die I2S-Pins (GPIO18-21) sind fest mit der PCM/I2S-Hardware des SoC
verbunden und werden über das Device-Tree-Overlay in der config.txt aktiviert,
nicht über Python. Die I2S-Werte in den Profilen dienen deshalb nur der
Verdrahtungsübersicht beim Start. Per Software umgeschaltet werden PTT-Pin,
LED-Pin und die Auswahl des Audiogeräts.

Verdrahtung prüfen:  python3 hardware_config.py [modell]
"""
import os
import sys
from dataclasses import dataclass
from typing import Optional, Tuple

DEFAULT_PI_MODEL = "pi2"
MODEL_ENV_VAR = "WALKIE_PI_MODEL"

# BCM-GPIO -> physischer Pin am 40-Pin-Header (gleich bei Pi 2 und Zero 2 W)
HEADER_40PIN = {
    17: 11,
    18: 12,
    19: 35,
    20: 38,
    21: 40,
    27: 13,
}


@dataclass(frozen=True)
class HardwareProfile:
    model_id: str
    name: str
    # Per Software genutzte GPIOs (BCM-Nummerierung)
    ptt_pin: int
    led_pin: int
    # I2S-Pins (BCM), fest durch die Hardware vorgegeben, nur zur Dokumentation
    i2s_bclk: int   # Bit Clock     -> Amp BCLK, Mikro SCK
    i2s_lrclk: int  # Word Select   -> Amp LRC,  Mikro WS
    i2s_din: int    # Daten Mikro -> Pi (Mikro SD)
    i2s_dout: int   # Daten Pi -> Amp (Amp DIN)
    # Namensbestandteile der I2S-Soundkarte in der PyAudio-Geräteliste
    # (kleingeschrieben; googlevoicehat-soundcard bzw. max98357a Overlay)
    audio_device_hints: Tuple[str, ...]
    # Fallback, falls keine Karte per Name gefunden wird (None = Standardgerät)
    input_device_index: Optional[int]
    output_device_index: Optional[int]
    header: dict


PROFILES = {
    # Bisheriges, getestetes Setup
    "pi2": HardwareProfile(
        model_id="pi2",
        name="Raspberry Pi 2 Model B",
        ptt_pin=17,
        led_pin=27,
        i2s_bclk=18,
        i2s_lrclk=19,
        i2s_din=20,
        i2s_dout=21,
        audio_device_hints=("voicehat", "max98357a"),
        input_device_index=0,
        output_device_index=0,
        header=HEADER_40PIN,
    ),
    # Gleicher 40-Pin-Header, gleiche I2S-Pins. Der Zero 2 W hat aber keinen
    # analogen Audioausgang, und je nach config.txt (HDMI-Audio) liegt die
    # I2S-Karte an einem anderen Geräteindex. Deshalb kein fester Index,
    # sondern Suche per Name und sonst das Standardgerät.
    "zero2w": HardwareProfile(
        model_id="zero2w",
        name="Raspberry Pi Zero 2 W",
        ptt_pin=17,
        led_pin=27,
        i2s_bclk=18,
        i2s_lrclk=19,
        i2s_din=20,
        i2s_dout=21,
        audio_device_hints=("voicehat", "max98357a"),
        input_device_index=None,
        output_device_index=None,
        header=HEADER_40PIN,
    ),
}


def load_profile(model=None):
    """Liefert das Hardware-Profil für den Modell-Bezeichner (oder aus WALKIE_PI_MODEL)."""
    key = (model or os.environ.get(MODEL_ENV_VAR) or DEFAULT_PI_MODEL).strip().lower()
    if key not in PROFILES:
        raise SystemExit(
            f"Unbekanntes Pi-Modell '{key}'. Erlaubt: {', '.join(PROFILES)}"
        )
    return PROFILES[key]


def find_audio_device(pa, kind, profile):
    """
    Sucht den PyAudio-Geräteindex der I2S-Soundkarte.

    kind: "input" (Mikrofon) oder "output" (Verstärker).
    Rückgabe: Geräteindex oder None (= PyAudio-Standardgerät).
    """
    channel_key = "maxInputChannels" if kind == "input" else "maxOutputChannels"
    for i in range(pa.get_device_count()):
        info = pa.get_device_info_by_index(i)
        if info.get(channel_key, 0) < 1:
            continue
        name = str(info.get("name", "")).lower()
        if any(hint in name for hint in profile.audio_device_hints):
            return i
    return profile.input_device_index if kind == "input" else profile.output_device_index


def _pin(profile, gpio):
    phys = profile.header.get(gpio)
    return f"GPIO{gpio:<2} (Pin {phys})" if phys else f"GPIO{gpio}"


def describe_wiring(profile):
    """Verdrahtungsübersicht als Text."""
    rows = [
        ("PTT-Taste", profile.ptt_pin, "Taster gegen GND (interner Pull-up)"),
        ("Status-LED", profile.led_pin, "LED mit Vorwiderstand gegen GND"),
        ("I2S BCLK", profile.i2s_bclk, "Amp BCLK + Mikro SCK"),
        ("I2S LRCLK", profile.i2s_lrclk, "Amp LRC + Mikro WS"),
        ("I2S DIN", profile.i2s_din, "Mikro SD"),
        ("I2S DOUT", profile.i2s_dout, "Amp DIN"),
    ]
    lines = [f"Hardware-Profil: {profile.name} ({profile.model_id})"]
    for label, gpio, target in rows:
        lines.append(f"  {label:<11} {_pin(profile, gpio):<17} -> {target}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(describe_wiring(load_profile(sys.argv[1] if len(sys.argv) > 1 else None)))

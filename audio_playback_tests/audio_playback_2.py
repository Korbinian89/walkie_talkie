import time
import wave
import numpy as np
import pyaudio
import RPi.GPIO as GPIO
from pydub import AudioSegment
from pydub.playback import play

# GPIO-Pin für Push-to-Talk-Taste
PTT_PIN = 17  

# Audio-Konfiguration
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 44100
CHUNK = 1024
RECORD_SECONDS = 3  # Maximale Aufnahmezeit oder bis Taste losgelassen wird

# GPIO-Setup
GPIO.setmode(GPIO.BCM)
GPIO.setup(PTT_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)

def record_audio():
    """Nimmt Audio auf, wenn die PTT-Taste gedrückt wird"""
    p = pyaudio.PyAudio()
    
    # Öffne I2S-Audiostream für Aufnahme
    stream = p.open(format=FORMAT,
                    channels=CHANNELS,
                    rate=RATE,
                    input=True,
                    input_device_index=1,  # I2S-Geräteindex (kann variieren)
                    frames_per_buffer=CHUNK)
    
    print("* Aufnahme startet - Halte Taste gedrückt *")
    
    frames = []
    
    # Aufnehmen solange Taste gedrückt ist
    while GPIO.input(PTT_PIN) == GPIO.LOW:
        data = stream.read(CHUNK)
        frames.append(data)
        
    print("* Aufnahme beendet *")
    
    # Stream schließen
    stream.stop_stream()
    stream.close()
    p.terminate()
    
    # Audio als WAV-Datei speichern
    filename = f"message_{int(time.time())}.wav"
    wf = wave.open(filename, 'wb')
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(p.get_sample_size(FORMAT))
    wf.setframerate(RATE)
    wf.writeframes(b''.join(frames))
    wf.close()
    
    return filename

def play_audio(filename):
    """Spielt eine Audiodatei über I2S-Verstärker ab"""
    audio = AudioSegment.from_wav(filename)
    play(audio)
    
    
play_audio("sample.wav")

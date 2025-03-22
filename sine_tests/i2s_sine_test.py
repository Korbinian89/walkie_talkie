import numpy as np
import sounddevice as sd
import time
import argparse

def generate_sine_wave(frequency, duration, sample_rate):
    """
    Generiert eine Sinuswelle mit der angegebenen Frequenz und Dauer.
    
    Args:
        frequency: Frequenz in Hz
        duration: Dauer in Sekunden
        sample_rate: Abtastrate in Hz
        
    Returns:
        Numpy-Array mit der Sinuswelle
    """
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    sine_wave = np.sin(2 * np.pi * frequency * t)
    
    # In Mono-Format umwandeln (Spaltenvektor)
    return sine_wave.reshape(-1, 1).astype(np.float32)

def play_sine_wave(frequency=440, duration=5.0, sample_rate=44100, output_device=None, volume=0.5):
    """
    Spielt eine Sinuswelle über das angegebene Ausgabegerät ab.
    
    Args:
        frequency: Frequenz in Hz
        duration: Dauer in Sekunden
        sample_rate: Abtastrate in Hz
        output_device: Index oder Name des Ausgabegeräts
        volume: Lautstärke (0.0 bis 1.0)
    """
    # Verfügbare Geräte ausgeben, falls output_device nicht angegeben ist
    if output_device is None:
        print("Verfügbare Audiogeräte:")
        print(sd.query_devices())
        
        default_output = sd.query_devices(kind='output')
        print(f"Standardausgabegerät: {default_output['name']}")
        output_device = default_output['name']
    
    print(f"Spiele Sinuston mit {frequency} Hz über Gerät: {output_device}")
    print(f"Dauer: {duration} Sekunden")
    print(f"Abtastrate: {sample_rate} Hz")
    print(f"Lautstärke: {volume*100}%")
    
    # Sinuswelle generieren
    sine_wave = generate_sine_wave(frequency, duration, sample_rate)
    
    # Lautstärke anpassen
    sine_wave *= volume
    
    try:
        # Sinuswelle abspielen
        sd.play(sine_wave, sample_rate, device=output_device)
        
        # Warten, bis die Wiedergabe abgeschlossen ist
        sd.wait()
        
        print("Wiedergabe abgeschlossen.")
        
    except KeyboardInterrupt:
        print("\nWiedergabe unterbrochen.")
        sd.stop()
    except Exception as e:
        print(f"Fehler: {e}")

def play_sweep(start_freq=100, end_freq=5000, duration=5.0, sample_rate=44100, output_device=None, volume=0.5):
    """
    Spielt einen Frequenzsweep (Gleitton) über das angegebene Ausgabegerät ab.
    
    Args:
        start_freq: Startfrequenz in Hz
        end_freq: Endfrequenz in Hz
        duration: Dauer in Sekunden
        sample_rate: Abtastrate in Hz
        output_device: Index oder Name des Ausgabegeräts
        volume: Lautstärke (0.0 bis 1.0)
    """
    # Verfügbare Geräte ausgeben, falls output_device nicht angegeben ist
    if output_device is None:
        print("Verfügbare Audiogeräte:")
        print(sd.query_devices())
        
        default_output = sd.query_devices(kind='output')
        print(f"Standardausgabegerät: {default_output['name']}")
        output_device = default_output['name']
    
    print(f"Spiele Frequenzsweep von {start_freq} Hz bis {end_freq} Hz über Gerät: {output_device}")
    print(f"Dauer: {duration} Sekunden")
    print(f"Abtastrate: {sample_rate} Hz")
    print(f"Lautstärke: {volume*100}%")
    
    # Zeit- und Frequenzarrays generieren
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    
    # Logarithmischen Frequenzsweep berechnen
    if start_freq > 0 and end_freq > 0:
        b = np.log(end_freq / start_freq) / duration
        freq = start_freq * np.exp(b * t)
    else:
        # Linearen Sweep als Fallback
        freq = np.linspace(start_freq, end_freq, len(t))
    
    # Phase durch Integration der momentanen Frequenz berechnen
    phase = 2 * np.pi * np.cumsum(freq) / sample_rate
    
    # Sweep-Signal generieren
    sweep = np.sin(phase).reshape(-1, 1).astype(np.float32)
    
    # Lautstärke anpassen
    sweep *= volume
    
    try:
        # Sweep abspielen
        sd.play(sweep, sample_rate, device=output_device)
        
        # Warten, bis die Wiedergabe abgeschlossen ist
        sd.wait()
        
        print("Wiedergabe abgeschlossen.")
        
    except KeyboardInterrupt:
        print("\nWiedergabe unterbrochen.")
        sd.stop()
    except Exception as e:
        print(f"Fehler: {e}")

def list_devices():
    """Alle verfügbaren Audiogeräte anzeigen"""
    print("\nVerfügbare Audiogeräte:")
    devices = sd.query_devices()
    for i, device in enumerate(devices):
        print(f"{i}: {device['name']} (Kanäle: In={device['max_input_channels']}, Out={device['max_output_channels']})")

if __name__ == "__main__":
    # Kommandozeilenargumente parsen
    parser = argparse.ArgumentParser(description="I2S Verstärker Sinuston-Test")
    parser.add_argument("--freq", type=float, default=440, help="Frequenz in Hz")
    parser.add_argument("--duration", type=float, default=5.0, help="Dauer in Sekunden")
    parser.add_argument("--rate", type=int, default=44100, help="Abtastrate in Hz")
    parser.add_argument("--output", type=str, help="Name oder Index des Ausgabegeräts")
    parser.add_argument("--volume", type=float, default=0.5, help="Lautstärke (0.0 bis 1.0)")
    parser.add_argument("--sweep", action="store_true", help="Frequenzsweep statt konstanten Ton abspielen")
    parser.add_argument("--start-freq", type=float, default=100, help="Startfrequenz für Sweep in Hz")
    parser.add_argument("--end-freq", type=float, default=5000, help="Endfrequenz für Sweep in Hz")
    parser.add_argument("--list", action="store_true", help="Verfügbare Audiogeräte anzeigen und beenden")
    
    args = parser.parse_args()
    
    if args.list:
        list_devices()
        exit(0)
    
    # Mit den angegebenen Parametern starten
    if args.sweep:
        play_sweep(
            start_freq=args.start_freq,
            end_freq=args.end_freq,
            duration=args.duration,
            sample_rate=args.rate,
            output_device=args.output,
            volume=args.volume
        )
    else:
        play_sine_wave(
            frequency=args.freq,
            duration=args.duration,
            sample_rate=args.rate,
            output_device=args.output,
            volume=args.volume
        )
import sounddevice as sd
import numpy as np
import time
import argparse

def record_and_playback(delay_seconds=1.0, duration=5.0, sample_rate=44100, input_device=None, output_device=None):
    """
    Nimmt Audio vom I2S-Mikrofon auf und gibt es nach einer Verzögerung über den I2S-Verstärker wieder.
    
    Args:
        delay_seconds: Verzögerungszeit in Sekunden
        duration: Aufnahmedauer in Sekunden
        sample_rate: Abtastrate in Hz
        input_device: Index oder Name des Eingabegeräts
        output_device: Index oder Name des Ausgabegeräts
    """
    # Verfügbare Geräte ausgeben, falls input_device oder output_device nicht angegeben sind
    if input_device is None or output_device is None:
        print("Verfügbare Audiogeräte:")
        print(sd.query_devices())
        
        if input_device is None:
            default_input = sd.query_devices(kind='input')
            print(f"Standardeingabegerät: {default_input['name']}")
            input_device = default_input['name']
        
        if output_device is None:
            default_output = sd.query_devices(kind='output')
            print(f"Standardausgabegerät: {default_output['name']}")
            output_device = default_output['name']
    
    print(f"Starte Aufnahme mit Gerät: {input_device}")
    print(f"Starte Wiedergabe mit Gerät: {output_device}")
    print(f"Verzögerung: {delay_seconds} Sekunden")
    print(f"Aufnahmedauer: {duration} Sekunden")
    print(f"Abtastrate: {sample_rate} Hz")
    
    # Puffergröße basierend auf der Verzögerung berechnen
    buffer_size = int(delay_seconds * sample_rate)
    
    # Ringpuffer für die Verzögerung initialisieren
    buffer = np.zeros((buffer_size, 1), dtype=np.float32)
    buffer_index = 0
    
    # Blockgröße für die Audioverarbeitung
    block_size = 1024
    
    # Event für die Synchronisation zwischen Aufnahme- und Wiedergabe-Callbacks
    #event = sd.Event()
    
    # Callback-Funktion für die Audioaufnahme
    def input_callback(indata, frames, time, status):
        nonlocal buffer_index
        
        if status:
            print(f"Eingabestatus: {status}")
        
        # Audiodaten in den Ringpuffer schreiben
        if buffer_index + frames <= buffer_size:
            buffer[buffer_index:buffer_index+frames] = indata
        else:
            # Wenn wir das Ende des Puffers erreichen, teilen wir die Daten auf
            first_part = buffer_size - buffer_index
            second_part = frames - first_part
            
            buffer[buffer_index:] = indata[:first_part]
            buffer[:second_part] = indata[first_part:]
        
        # Ringpufferindex aktualisieren
        buffer_index = (buffer_index + frames) % buffer_size
        
        return None
    
    # Callback-Funktion für die Audiowiedergabe
    def output_callback(outdata, frames, time, status):
        nonlocal buffer_index
        
        if status:
            print(f"Ausgabestatus: {status}")
        
        # Aktuelle Position zum Lesen aus dem Puffer berechnen
        # Wir lesen aus dem Puffer mit einer Verzögerung relativ zur aktuellen Schreibposition
        read_index = (buffer_index - frames) % buffer_size
        
        # Verzögerte Audiodaten für die Ausgabe abrufen
        if read_index + frames <= buffer_size:
            outdata[:] = buffer[read_index:read_index+frames]
        else:
            first_part = buffer_size - read_index
            second_part = frames - first_part
            
            outdata[:first_part] = buffer[read_index:]
            outdata[first_part:] = buffer[:second_part]
        
        return None
    
    try:
        # Eingabestream für das Mikrofon öffnen
        input_stream = sd.InputStream(
            device=input_device,
            channels=1,
            samplerate=sample_rate,
            blocksize=block_size,
            callback=input_callback
        )
        
        # Ausgabestream für den Verstärker öffnen
        output_stream = sd.OutputStream(
            device=output_device,
            channels=1,
            samplerate=sample_rate,
            blocksize=block_size,
            callback=output_callback
        )
        
        # Beide Streams starten
        with input_stream, output_stream:
            print("Aufnahme und Wiedergabe gestartet. Drücken Sie Strg+C zum Beenden.")
            
            # Für die angegebene Dauer laufen lassen
            sd.sleep(int(duration * 1000))
            
    except KeyboardInterrupt:
        print("\nAufnahme und Wiedergabe gestoppt.")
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
    parser = argparse.ArgumentParser(description="I2S Mikrofon-Aufnahme und verzögerte Wiedergabe")
    parser.add_argument("--delay", type=float, default=1.0, help="Verzögerungszeit in Sekunden")
    parser.add_argument("--duration", type=float, default=60.0, help="Laufzeit des Programms in Sekunden")
    parser.add_argument("--rate", type=int, default=44100, help="Abtastrate in Hz")
    parser.add_argument("--input", type=str, help="Name oder Index des Eingabegeräts")
    parser.add_argument("--output", type=str, help="Name oder Index des Ausgabegeräts")
    parser.add_argument("--list", action="store_true", help="Verfügbare Audiogeräte anzeigen und beenden")
    
    args = parser.parse_args()
    
    if args.list:
        list_devices()
        exit(0)
    
    # Mit den angegebenen Parametern starten
    record_and_playback(
        delay_seconds=args.delay, 
        duration=args.duration, 
        sample_rate=args.rate,
        input_device=args.input,
        output_device=args.output
    )

import time
import wave
import numpy as np
import pyaudio
import RPi.GPIO as GPIO
import paho.mqtt.client as mqtt
import os
import base64
import json
import uuid
import threading
from hardware_config import load_profile, find_audio_device, describe_wiring

# Hardware-Profil (Pi-Modell über WALKIE_PI_MODEL wählen: "pi2" oder "zero2w")
HW = load_profile()

# Konfiguration
PTT_PIN = HW.ptt_pin  # GPIO-Pin für Push-to-Talk-Taste
LED_PIN = HW.led_pin  # GPIO-Pin für Status-LED
FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 48000
CHUNK = 1024
VAD_THRESHOLD = 500  # Schwellenwert für Spracherkennung

# MQTT-Konfiguration
MQTT_BROKER = "broker.hivemq.com"  # Öffentlicher Broker für Tests (für Produktion eigenen Server verwenden)
MQTT_PORT = 1883
MQTT_TOPIC_BASE = "walkie-talkie"
DEVICE_ID = str(uuid.uuid4())[:8]  # Eindeutige Geräte-ID
GROUP_ID = "default"  # Gruppen-ID für die Kommunikation - kann angepasst werden

# GPIO-Setup
GPIO.setmode(GPIO.BCM)
GPIO.setup(PTT_PIN, GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(LED_PIN, GPIO.OUT)

# Globale Variablen
is_playing = False
audio_queue = []
queue_lock = threading.Lock()

def blink_led(duration=0.1, count=1):
    """Lässt die LED blinken"""
    for _ in range(count):
        GPIO.output(LED_PIN, GPIO.HIGH)
        time.sleep(duration)
        GPIO.output(LED_PIN, GPIO.LOW)
        time.sleep(duration)

def detect_voice_activity(audio_data, threshold=VAD_THRESHOLD):
    """Einfache Spracherkennung basierend auf Amplitude"""
    audio_array = np.frombuffer(audio_data, dtype=np.int16)
    mean = np.abs(audio_array).mean() 
    #print(f"Mittelwert Datensatz: {mean}")
    return mean > threshold

def record_audio():
    """Nimmt Audio auf, wenn Sprache erkannt wird oder Taste gedrückt ist"""
    p = pyaudio.PyAudio()
    
    # Verfügbare Audio-Geräte ausgeben
    print("Verfügbare Audio-Geräte:")
    for i in range(p.get_device_count()):
        dev_info = p.get_device_info_by_index(i)
        print(f"Index {i}: {dev_info['name']}")
    
    # I2S-Geräteindex (Suche per Name, sonst Fallback aus dem Hardware-Profil)
    device_index = find_audio_device(p, "input", HW)
    print(f"Eingabegerät-Index: {device_index}")

    # Öffne I2S-Audiostream für Aufnahme
    try:
        stream = p.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=RATE,
                        input=True,
                        input_device_index=device_index,
                        frames_per_buffer=CHUNK)
    except Exception as e:
        print(f"Fehler beim Öffnen des Audio-Streams: {e}")
        print("Versuche Standard-Gerät...")
        stream = p.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=RATE,
                        input=True,
                        frames_per_buffer=CHUNK)
    
    print("* Bereit für Aufnahme - Drücke Taste oder sprich *")
    
    frames = []
    recording = False
    #recording = True # TODO Aktiviert weil keine Taste
    silence_frames = 0
    delay_frames = 0
    max_silence_frames = int(3.0 * (RATE / CHUNK))  # 3 Sekunden Stille beenden die Aufnahme
    
    try:
        while True:
            data = stream.read(CHUNK, exception_on_overflow=False)
            
            # skip the first 4 frames - due to noise 
            if delay_frames < 4:
                delay_frames += 1
                continue
            
            # PTT-Taste hat Vorrang
            if GPIO.input(PTT_PIN) == GPIO.LOW:
                if not recording:
                    recording = True
                    frames = []  # Starte neue Aufnahme
                    print("* Aufnahme gestartet (PTT) *")
                    GPIO.output(LED_PIN, GPIO.HIGH)  # LED an
                
                frames.append(data)
                silence_frames = 0
            
            # Spracherkennung als Alternative zur PTT-Taste
            elif recording or detect_voice_activity(data):
                if not recording:
                    recording = True
                    frames = []  # Starte neue Aufnahme
                    print("* Aufnahme gestartet (VAD) *")
                    GPIO.output(LED_PIN, GPIO.HIGH)  # LED an
                
                frames.append(data)
                
                # Prüfe auf Stille am Ende der Aufnahme
                if not detect_voice_activity(data):
                    silence_frames += 1
                else:
                    silence_frames = 0
                
                # Beende Aufnahme nach bestimmter Stillezeit
                if silence_frames >= max_silence_frames:
                    print("Silence Abbruch")
                    break
            
            # Abbruch, wenn zu wenig Daten aufgenommen wurden
            if recording and len(frames) < 5:  # Mindestens 5 Frames
                continue
            
            # Beende die Aufnahme, wenn genug Daten vorhanden sind
            if recording and len(frames) > 0 and silence_frames >= max_silence_frames:
                break
    
    except KeyboardInterrupt:
        pass
    finally:
        if recording:
            print("* Aufnahme beendet *")
            GPIO.output(LED_PIN, GPIO.LOW)  # LED aus
        
        # Stream schließen
        stream.stop_stream()
        stream.close()
        p.terminate()
    
    # Prüfe, ob genug Audiodaten vorhanden sind
    if len(frames) < 10:  # Weniger als 10 Frames sind wahrscheinlich kein gültiges Audio
        print("Aufnahme zu kurz - verwerfe")
        return None
    
    # Audio als WAV-Datei speichern
    filename = f"message_{int(time.time())}.wav"
    wf = wave.open(filename, 'wb')
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(p.get_sample_size(FORMAT))
    wf.setframerate(RATE)
    wf.writeframes(b''.join(frames))
    wf.close()
    
    return filename

def play_audio_worker():
    """Hintergrund-Thread zum Abspielen von Audio aus der Warteschlange"""
    global is_playing, audio_queue
    
    while True:
        # Warte, bis Audio in der Warteschlange ist
        if len(audio_queue) > 0:
            with queue_lock:
                filename = audio_queue.pop(0)
                is_playing = True
            
            try:
                # Audio abspielen
                print(f"Spiele Audio ab: {filename}")
                GPIO.output(LED_PIN, GPIO.HIGH)  # LED an während des Abspielens
                
                p = pyaudio.PyAudio()
                
                # I2S-Geräteindex für Ausgabe (Suche per Name, sonst Fallback aus dem Hardware-Profil)
                device_index = find_audio_device(p, "output", HW)
                
                try:
                    # WAV-Datei laden
                    wf = wave.open(filename, 'rb')
                    
                    # Stream öffnen
                    try:
                        stream = p.open(format=p.get_format_from_width(wf.getsampwidth()),
                                        channels=wf.getnchannels(),
                                        rate=wf.getframerate(),
                                        output=True,
                                        output_device_index=device_index)
                    except Exception as e:
                        print(f"Fehler beim Öffnen des Ausgabe-Streams: {e}")
                        print("Versuche Standard-Gerät...")
                        stream = p.open(format=p.get_format_from_width(wf.getsampwidth()),
                                        channels=wf.getnchannels(),
                                        rate=wf.getframerate(),
                                        output=True)
                    
                    # Audio-Daten lesen und abspielen
                    data = wf.readframes(CHUNK)
                    while data:
                        stream.write(data)
                        data = wf.readframes(CHUNK)
                    
                    # Aufräumen
                    stream.stop_stream()
                    stream.close()
                    wf.close()
                    
                except Exception as e:
                    print(f"Fehler beim Abspielen: {e}")
                
                finally:
                    p.terminate()
                    
            except Exception as e:
                print(f"Allgemeiner Fehler beim Abspielen: {e}")
            
            finally:
                GPIO.output(LED_PIN, GPIO.LOW)  # LED aus
                is_playing = False
                
                # Temporäre Datei löschen
                try:
                    if os.path.exists(filename):
                        os.remove(filename)
                        print(f"Lösche {filename}")
                except Exception as e:
                    print(f"Fehler beim Löschen der Datei: {e}")
        
        time.sleep(0.1)  # Kurze Pause um CPU-Last zu reduzieren

# MQTT-Callbacks
def on_connect(client, userdata, flags, rc):
    """Callback für erfolgreiche MQTT-Verbindung"""
    print(f"Verbunden mit MQTT-Broker mit Code {rc}")
    
    # Auf den Gruppen-Topic abonnieren
    topic = f"{MQTT_TOPIC_BASE}/{GROUP_ID}"
    client.subscribe(topic)
    print(f"Abonniert Topic: {topic}")
    
    # Anmeldung des Geräts im Netzwerk
    payload = {
        "device_id": DEVICE_ID,
        "status": "online",
        "timestamp": time.time()
    }
    client.publish(f"{MQTT_TOPIC_BASE}/presence", json.dumps(payload))
    
    # Erfolgreiches Verbinden signalisieren
    blink_led(0.1, 3)

def on_message(client, userdata, msg):
    """Callback für empfangene MQTT-Nachrichten"""
    global audio_queue
    
    try:
        print("On Message")
        data = json.loads(msg.payload)
        
        # TODO: Ignoriere eigene Nachrichten
        # Ignoriere eigene Nachrichten
        #if data.get("sender_id") == DEVICE_ID:
        #    return
        
        print(f"Nachricht empfangen von {data.get('sender_id')}")
        blink_led(0.05, 2)  # Kurzes Blinken zeigt Nachrichtenempfang an
        
        # Audio-Daten extrahieren und speichern
        audio_data = base64.b64decode(data.get("audio_data"))
        temp_filename = f"received_{data.get('timestamp')}.wav"
        
        # Name des Files ist der Zeitstempel
        with open(temp_filename, "wb") as f:
            f.write(audio_data)
        
        # In die Abspiel-Warteschlange einfügen
        with queue_lock:
            audio_queue.append(temp_filename)
        
    except Exception as e:
        print(f"Fehler beim Verarbeiten der Nachricht: {e}")

def send_audio_message(filename):
    """Sendet eine Audiodatei über MQTT"""
    if not filename or not os.path.exists(filename):
        print("Keine gültige Audiodatei zum Senden")
        return
    
    try:
        # Audiodatei einlesen und in Base64 kodieren
        with open(filename, "rb") as f:
            audio_data = base64.b64encode(f.read()).decode("utf-8")
        
        # Nachricht erstellen
        message = {
            "sender_id": DEVICE_ID,
            "timestamp": time.time(),
            "audio_data": audio_data
        }
        
        # Nachricht veröffentlichen
        topic = f"{MQTT_TOPIC_BASE}/{GROUP_ID}"
        result = client.publish(topic, json.dumps(message))
        
        if result.rc == mqtt.MQTT_ERR_SUCCESS:
            print(f"Nachricht erfolgreich gesendet an {topic}")
            blink_led(0.05, 1)  # Kurzes Blinken zeigt das Senden an
        else:
            print(f"Fehler beim Senden: {result.rc}")
        
    except Exception as e:
        print(f"Fehler beim Senden der Nachricht: {e}")

def main():
    """Hauptfunktion"""
    print(f"Walkie-Talkie gestartet - Geräte-ID: {DEVICE_ID}")
    print(f"Gruppe: {GROUP_ID}")
    print(describe_wiring(HW))
    
    # Starte den Audio-Player-Thread
    player_thread = threading.Thread(target=play_audio_worker, daemon=True)
    player_thread.start()
    
    try:
        while True:
            # Warte auf PTT-Tastendruck oder Voice Activity
            filename = record_audio()
            
            # TODO: Überschreibe weil kein mikro
            #filename = "sample.wav"
            
            if filename:
                # Sende die Audionachricht
                print(f"Sende Datei: {filename}")
                send_audio_message(filename)
                # Lösche die temporäre Datei
                try:
                    print(f"Lösche Datei: {filename}")
                    os.remove(filename)
                except:
                    pass
            print("Sleep start")
            time.sleep(5)  # Kurze Pause um CPU-Last zu reduzieren
            print("Sleep ende")
            
    except KeyboardInterrupt:
        print("Programm wird beendet")
    finally:
        # Aufräumen
        client.publish(f"{MQTT_TOPIC_BASE}/presence", 
                      json.dumps({"device_id": DEVICE_ID, "status": "offline"}))
        client.loop_stop()
        client.disconnect()
        GPIO.cleanup()

if __name__ == "__main__":
    # MQTT-Client initialisieren
    # paho-mqtt 2.x braucht die Callback-API-Version, 1.x kennt den Parameter nicht
    if hasattr(mqtt, "CallbackAPIVersion"):
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
    else:
        client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    
    # Mit Broker verbinden
    try:
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        client.loop_start()  # Hintergrund-Thread starten
    except Exception as e:
        print(f"Fehler beim Verbinden mit MQTT-Broker: {e}")
        GPIO.cleanup()
        exit(1)
    
    # Hauptprogramm starten
    main()

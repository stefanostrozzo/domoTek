import paho.mqtt.client as mqtt
import time
from datetime import datetime
from dataclasses import dataclass
from typing import List

# Definiamo la classe dati che avrà l'attributo __dict__ richiesto dal handler
@dataclass
class MqttMessage:
    topic: str
    payload: str
    qos: int
    timestamp: str

def scan() -> List[MqttMessage]:
    found_messages = []
    
    def on_message(client, userdata, msg):
        try:
            decoded_payload = msg.payload.decode()
        except UnicodeDecodeError:
            decoded_payload = str(msg.payload)

        # Crea un oggetto MqttMessage invece di un dizionario raw
        message_obj = MqttMessage(
            topic=msg.topic,
            payload=decoded_payload,
            qos=msg.qos,
            timestamp=datetime.now().isoformat()
        )
        found_messages.append(message_obj)
    
    client = mqtt.Client()
    client.on_message = on_message
    
    try:
        # Nota: Assicurati che un broker sia attivo su localhost o cambia l'IP
        client.connect("localhost", 1883, 60)
        client.subscribe("#")
        
        client.loop_start()
        # Ascolta per 10 secondi
        time.sleep(10)
        client.loop_stop()
        client.disconnect()
        
    except Exception as e:
        print(f"Errore connessione MQTT: {e}")
        # In caso di errore ritorniamo comunque una lista (vuota o parziale)
        # per evitare crash nel protocol_handler
        return []
    
    # Restituisce la LISTA di oggetti, non un dizionario wrapper
    return found_messages
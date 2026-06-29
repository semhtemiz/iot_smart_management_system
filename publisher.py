import time
import json
import random
import threading
import paho.mqtt.client as mqtt
import os

# Eğer docker üzerinden port forwarding kullanıyorsanız ve PC'de çalıştırıyorsanız
# README'de belirtildiği gibi port 1884'tür.
MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))

PROJECTS = [
    "akilli_ev_havalandirma", "akilli_ev_isitma", "akilli_ev_isiklandirma",
    "akilli_tarim_isitma", "akilli_tarim_sulama", "akilli_tarim_isiklandirma"
]

def generate_payload(project):
    payload = {}
    if project == "akilli_ev_havalandirma":
        payload = {"pm25": round(random.uniform(5, 50), 2), "co2": round(random.uniform(400, 1000), 2), "fan_durumu": random.choice([0, 1])}
    elif project == "akilli_ev_isitma":
        payload = {"oda_sicakligi": round(random.uniform(18, 28), 2), "oda_nemi": round(random.uniform(30, 60), 2), "kombi_durumu": random.choice([0, 1])}
    elif project == "akilli_ev_isiklandirma":
        payload = {"isik_seviyesi": round(random.uniform(0, 100), 2), "hareket": random.choice([0, 1]), "lamba_durumu": random.choice([0, 1])}
    elif project == "akilli_tarim_isitma":
        payload = {"toprak_sicakligi": round(random.uniform(10, 30), 2), "hava_sicakligi": round(random.uniform(15, 35), 2), "isitici_durumu": random.choice([0, 1])}
    elif project == "akilli_tarim_sulama":
        payload = {"toprak_nemi": round(random.uniform(20, 80), 2), "su_seviyesi": round(random.uniform(0, 100), 2), "pompa_durumu": random.choice([0, 1])}
    elif project == "akilli_tarim_isiklandirma":
        payload = {"isik_siddeti": round(random.uniform(100, 1000), 2), "lamba_durumu": random.choice([0, 1])}
    else:
        payload = {"sensor_verisi": random.uniform(0, 100)}
        
    payload["timestamp"] = int(time.time())
    return payload

class DeviceSimulator:
    def __init__(self, project, group_no, telemetry_type="telemetry", interval=5):
        self.project = project
        self.group_no = group_no
        self.telemetry_type = telemetry_type
        self.interval = interval
        self.topic = f"{self.project}/{self.group_no}/{self.telemetry_type}"
        self.client = mqtt.Client(client_id=f"sim_{project}_{group_no}", protocol=mqtt.MQTTv311)
        self.running = False

    def connect(self):
        try:
            self.client.connect(MQTT_BROKER, MQTT_PORT, 60)
            self.client.loop_start()
            self.running = True
        except Exception as e:
            print(f"[{self.topic}] Bağlantı hatası: {e}")

    def disconnect(self):
        self.running = False
        self.client.loop_stop()
        self.client.disconnect()

    def run(self):
        self.connect()
        while True:
            # Rastgele kopma simülasyonu: %5 ihtimalle cihaz hattan düşer
            if random.random() < 0.05:
                print(f"\n--- [{self.topic}] BAĞLANTI KOPTU (Simülasyon) ---")
                self.disconnect()
                # 15 ile 30 saniye arası çevrimdışı kal
                time.sleep(random.uniform(15, 30))
                print(f"--- [{self.topic}] YENİDEN BAĞLANILIYOR... ---\n")
                self.connect()

            if self.running:
                payload = json.dumps(generate_payload(self.project))
                try:
                    self.client.publish(self.topic, payload)
                    print(f"[{self.topic}] [{self.interval}s] Gönderildi: {payload}")
                except Exception as e:
                    print(f"Gönderim hatası: {e}")
            
            time.sleep(self.interval)

import sys

def main():
    devices = []
    
    # 6 farklı cihaz simüle edelim
    for _ in range(6):
        project = random.choice(PROJECTS)
        group_no = random.randint(2, 17)
        # Sensör türü (telemetry) veya doğrudan veri türü belirtilebilir
        telemetry = random.choice(["telemetry", "sensor_data"])
        # Cihazlar 2 ile 8 saniye arasında farklı periyotlarla veri göndersin
        interval = random.choice([2, 4, 6, 8])
        
        device = DeviceSimulator(project, group_no, telemetry, interval)
        devices.append(device)
    
    print("IoT Cihaz Simülasyonu Başlatıldı...")
    print(f"Hedef Broker: {MQTT_BROKER}:{MQTT_PORT}")
    print("Cihazlar farklı aralıklarla veri gönderip, rastgele zamanlarda hattan düşeceklerdir.\n")
    
    threads = []
    for d in devices:
        t = threading.Thread(target=d.run)
        t.daemon = True
        t.start()
        threads.append(t)
        
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[CTRL+C] Sistem anında durduruluyor...")
        os._exit(0)

if __name__ == '__main__':
    main()

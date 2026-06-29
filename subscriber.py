import paho.mqtt.client as mqtt
import os

# ==============================================================
# AYARLAR
# ==============================================================
MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
TOPIC = os.getenv("MQTT_TOPIC", "+/+/+") # Tüm verileri dinlemek için wildcard

# Broker'a bağlanıldığında çalışacak fonksiyon
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[{MQTT_BROKER}:{MQTT_PORT}] adresindeki broker'a başarıyla bağlanıldı!")
        # Bağlantı kurulur kurulmaz TOPIC'e abone oluyoruz
        client.subscribe(TOPIC)
        print(f"[{TOPIC}] topic'i dinleniyor...\n")
    else:
        print(f"Bağlantı başarısız oldu. Hata kodu: {rc}")

# Yeni bir mesaj geldiğinde çalışacak fonksiyon
def on_message(client, userdata, msg):
    print(f"[{msg.topic}] üzerinden yeni mesaj geldi: ")
    print(f" -> {msg.payload.decode('utf-8')}\n")

# İstemciyi oluştur ve ayarları yap
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

try:
    # Broker'a bağlan ve sonsuz döngüde dinlemeye başla
    client.connect(MQTT_BROKER, MQTT_PORT, 60)
    client.loop_forever() # Sürekli çalışarak dinlemede kalmasını sağlar
except KeyboardInterrupt:
    print("\nDinleme sonlandırılıyor...")
    client.disconnect()

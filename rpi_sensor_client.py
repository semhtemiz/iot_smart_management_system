import time
import json
import os
import paho.mqtt.client as mqtt

# ==============================================================
# AYARLAR (Bu kısmı kendi ağınıza göre düzenleyin)
# ==============================================================
# Eğer ana sunucu (Docker) bilgisayarınızda çalışıyorsa,
# bilgisayarınızın yerel Wi-Fi IP adresini buraya yazın (Örn: 192.168.1.50)
# Eğer her şey bu Raspberry Pi içindeyse "localhost" kalabilir.
MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost") 
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))
TOPIC = os.getenv("MQTT_TOPIC", "akilli_tarim_sulama/3/telemetry")

# MQTT Bağlantı fonksiyonu
def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"[{MQTT_BROKER}] adresindeki MQTT Broker'a bağlandı!")
    else:
        print(f"Bağlantı hatası, kod: {rc}")

# İstemciyi oluştur ve bağlan
client = mqtt.Client()
client.on_connect = on_connect
client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.loop_start()

try:
    print("Veri gönderimi başlıyor. Çıkmak için CTRL+C yapın.")
    while True:
        # --------------------------------------------------------
        # BURADA GERÇEK SENSÖR OKUMA İŞLEMİNİZİ YAPACAKSINIZ
        # Örnek: import Adafruit_DHT kullanarak sıcaklık okumak vb.
        # Biz şimdilik test amaçlı manuel değerler atıyoruz.
        # --------------------------------------------------------
        
        okunan_nem = 45.5 # DHT veya HW-390'dan okuduğunuz değer
        pompa_acik_mi = "kapali" 

        # Veriyi JSON formatına çeviriyoruz (Grafana ve backend bunu bekliyor)
        payload = {
            "toprak_nemi": okunan_nem,
            "pompa_durumu": pompa_acik_mi
        }
        
        # Veriyi JSON string'e çevir
        json_data = json.dumps(payload)
        
        # MQTT üzerinden gönder
        client.publish(TOPIC, json_data)
        print(f"Gönderildi -> {TOPIC}: {json_data}")
        
        # 5 saniyede bir veri gönder
        time.sleep(5)

except KeyboardInterrupt:
    print("Durduruluyor...")
    client.loop_stop()
    client.disconnect()

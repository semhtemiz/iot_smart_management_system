<div align="center">

# 🌐 AKILLI SİSTEMLER YÖNETİM BİRİMİ
### Yeni Nesil IoT Telemetri Paneli & Yapay Zeka Destekli Sistem Analisti

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)](https://reactjs.org/)
[![InfluxDB](https://img.shields.io/badge/InfluxDB-22ADF6?style=for-the-badge&logo=influxdb&logoColor=white)](https://www.influxdata.com/)
[![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://www.docker.com/)
[![Google Gemini](https://img.shields.io/badge/Gemini_AI-8E75B2?style=for-the-badge&logo=google&logoColor=white)](https://deepmind.google/technologies/gemini/)

<p align="center">
  <b>Semih Temiz</b> • Bilgisayar Mühendisi<br>
  <i>Binlerce sensör verisini anlık işleyen, depolayan ve fiziksel anomalileri yapay zeka ile yorumlayan otonom merkez.</i>
</p>

</div>

---

## 💡 Proje Hakkında

Akıllı Ev, Akıllı Tarım ve Endüstriyel Havalandırma gibi farklı uç noktalardan (Edge Devices) gelen yüksek frekanslı telemetri verilerini tek bir merkezde topluyoruz. Gerçek zamanlı akış izleme, sensör gürültüsü filtreleme ve **Google Gemini AI** entegrasyonu sayesinde sistem saniyeler içinde mühendislik düzeyinde teşhisler koyabiliyor.

> *"Bu adımı yaparken sensör kopma simülasyonları ve veri tutarsızlığı gibi bazı hatalarla karşılaştım, ancak araştırarak ve event-driven (olay güdümlü) mimariyi güçlendirerek en stabil çözümü buldum."*

---

## 🌟 Öne Çıkan Özellikler

* **⚡ Anlık Akış İzleme (Live Telemetry):** 5 saniyelik periyotlarla güncellenen kesintisiz grafikler ve canlı veri akışı.
* **🧠 Otonom AI Analisti:** Google Gemini modelleri ile entegre çalışan akıllı asistan. Sensör verilerini okur, ani sıçramaları (spike) tespit eder ve mantıksal açıklamalar sunar.
* **🍓 Donanım & Simülasyon Desteği:** Gerçek Raspberry Pi cihazlarıyla çalışabildiği gibi, içerisinde 10'dan fazla sensörü simüle eden gelişmiş bir test aracı barındırır.
* **🛡️ Esnek & Güvenli Altyapı:** Ortam değişkenleriyle (`.env`) tam yapılandırılabilir, Docker ile saniyeler içinde izole olarak çalıştırılabilir.

---

## 📸 Ekran Görüntüleri

Aşağıdaki alanlara projenden aldığın ekran görüntülerini ekleyerek bu paneli bir vitrine dönüştürebilirsin. *(Resimleri `docs/screenshots/` klasörüne eklemen yeterlidir)*

### 📊 Canlı İzleme ve Grafikler
> *Ekran görüntünü `docs/screenshots/dashboard.png` olarak kaydettiğinde burada otomatik görünecektir.*

![Canlı Dashboard](docs/screenshots/dashboard.png)

### 🤖 Yapay Zeka Asistanı Çözümlemesi
> *Ekran görüntünü `docs/screenshots/ai_chat.png` olarak kaydettiğinde burada otomatik görünecektir.*

![AI Analiz Paneli](docs/screenshots/ai_chat.png)

---

## 🏗 Mimari ve Veri Akışı

Sistemdeki servisler birbirinden bağımsız çalışarak maksimum performans sağlar:

```mermaid
graph LR
    A[IoT Cihazları / Simülatör] -->|MQTT Publish| B(Eclipse Mosquitto)
    B -->|Subscribe| C[Python Backend API]
    C -->|Zaman Serisi Kayıt| D[(InfluxDB 2.x)]
    E[React Dashboard] -->|REST / Sorgu| F[FastAPI AI Servisi]
    F -->|Flux Query| D
    F <-->|Anomali Analizi| G[Google Gemini AI]
```

---

## 🚀 Hızlı Başlangıç

Projeyi yerel bilgisayarında veya sunucunda 3 basit adımda çalıştırabilirsin:

### 1️⃣ Yapılandırma
Örnek yapılandırma dosyasını kopyalayarak kendi API anahtarını tanımla:
```bash
cp .env.example .env
# .env dosyasını açarak GEMINI_API_KEY değerini girin
```

### 2️⃣ Docker ile Başlatma
Tüm mikroservis altyapısını arka planda çalıştır:
```bash
docker compose up -d
```

### 3️⃣ Veri Simülasyonunu Tetikleme
Sistemde veri akışını başlatmak için simülatörü çalıştır:
```bash
python publisher.py
```

🎉 **Tebrikler!** Sistem hazır. Tarayıcından **`http://localhost:5173`** adresine giderek paneli kullanmaya başlayabilirsin.

---

## 📁 Proje Yapısı

```text
├── ai_backend/          # Gemini AI entegrasyonu ve Flux sorgu servisi (FastAPI)
├── backend/             # MQTT dinleyici ve veritabanı yazıcı servis
├── frontend/            # Glassmorphic tasarımlı React + Vite arayüzü
├── influxdb/            # Zaman serisi veritabanı konfigürasyonları
├── mosquitto/           # MQTT Broker ayarları
├── publisher.py         # Çoklu sensör ve bağlantı kopma simülatörü
├── rpi_sensor_client.py # Raspberry Pi donanım istemci şablonu
└── docker-compose.yml   # Konteyner orkestrasyonu
```

---
<div align="center">
  <b>Semih Temiz</b> tarafından tasarlanmıştır • © 2026
</div>

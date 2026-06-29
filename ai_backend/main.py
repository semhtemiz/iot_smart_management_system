from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from influxdb_client import InfluxDBClient
import os
import random
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

app = FastAPI()

# Allow CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

INFLUXDB_URL = os.getenv("INFLUXDB_URL", "http://localhost:8086")
INFLUXDB_TOKEN = os.getenv("INFLUXDB_TOKEN", "iotgroup1-token-secret-key")
INFLUXDB_ORG = os.getenv("INFLUXDB_ORG", "iotgroup1")
INFLUXDB_BUCKET = os.getenv("INFLUXDB_BUCKET", "iot_yeni_veri")

client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
query_api = client.query_api()

# Configure Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

CACHED_MODEL_NAME = None

def get_best_model():
    global CACHED_MODEL_NAME
    if CACHED_MODEL_NAME:
        return CACHED_MODEL_NAME
    
    available_models = []
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            available_models.append(m.name)
            
    if not available_models:
        raise Exception("API anahtarınıza tanımlı geçerli bir AI modeli (generateContent destekleyen) bulunamadı.")
        
    for m in available_models:
        if "gemini-1.5-flash" in m:
            CACHED_MODEL_NAME = m.replace("models/", "")
            return CACHED_MODEL_NAME
            
    CACHED_MODEL_NAME = available_models[0].replace("models/", "")
    return CACHED_MODEL_NAME

@app.get("/api/projects")
def get_projects(mode: str = Query("live")):
    if mode == "live":
        query = f'''
        from(bucket: "{INFLUXDB_BUCKET}")
          |> range(start: -30s)
          |> filter(fn: (r) => r["_measurement"] == "iot_data")
          |> keep(columns: ["problem_id"])
          |> distinct(column: "problem_id")
        '''
    else:
        query = f'''
        import "influxdata/influxdb/schema"
        schema.measurementTagValues(bucket: "{INFLUXDB_BUCKET}", measurement: "iot_data", tag: "problem_id")
        '''
    try:
        tables = query_api.query(query, org=INFLUXDB_ORG)
        projects = [record.get_value() for table in tables for record in table.records]
        return {"projects": projects}
    except Exception as e:
        return {"error": str(e), "projects": []}

@app.get("/api/teams")
def get_teams(project: str = Query(...), mode: str = Query("live")):
    time_range = "-30s" if mode == "live" else "-30d"
    query = f'''
    from(bucket: "{INFLUXDB_BUCKET}")
      |> range(start: {time_range})
      |> filter(fn: (r) => r["_measurement"] == "iot_data")
      |> filter(fn: (r) => r["problem_id"] == "{project}")
      |> keep(columns: ["takim_no"])
      |> distinct(column: "takim_no")
    '''
    try:
        tables = query_api.query(query, org=INFLUXDB_ORG)
        teams = list(set([record.get_value() for table in tables for record in table.records]))
        teams.sort(key=lambda x: int(x) if x.isdigit() else x)
        return {"teams": teams}
    except Exception as e:
        return {"error": str(e), "teams": []}

@app.get("/api/fields")
def get_fields(project: str = Query(None), team: str = Query(None), mode: str = Query("live")):
    time_range = "-30s" if mode == "live" else "-30d"
    
    if project and team:
        query = f'''
        from(bucket: "{INFLUXDB_BUCKET}")
          |> range(start: {time_range})
          |> filter(fn: (r) => r["_measurement"] == "iot_data")
          |> filter(fn: (r) => r["problem_id"] == "{project}")
          |> filter(fn: (r) => r["takim_no"] == "{team}")
          |> keep(columns: ["_field"])
          |> distinct(column: "_field")
        '''
    elif project:
        query = f'''
        from(bucket: "{INFLUXDB_BUCKET}")
          |> range(start: {time_range})
          |> filter(fn: (r) => r["_measurement"] == "iot_data")
          |> filter(fn: (r) => r["problem_id"] == "{project}")
          |> keep(columns: ["_field"])
          |> distinct(column: "_field")
        '''
    else:
        if mode == "live":
            query = f'''
            from(bucket: "{INFLUXDB_BUCKET}")
              |> range(start: {time_range})
              |> filter(fn: (r) => r["_measurement"] == "iot_data")
              |> keep(columns: ["_field"])
              |> distinct(column: "_field")
            '''
        else:
            query = f'''
            import "influxdata/influxdb/schema"
            schema.measurementFieldKeys(bucket: "{INFLUXDB_BUCKET}", measurement: "iot_data")
            '''
    try:
        tables = query_api.query(query, org=INFLUXDB_ORG)
        fields = list(set([record.get_value() for table in tables for record in table.records]))
        fields.sort()
        return {"fields": fields}
    except Exception as e:
        return {"error": str(e), "fields": []}

@app.get("/api/data")
def get_data(project: str = Query(...), team: str = Query(...), field: str = Query(...), mode: str = Query("live")):
    time_range = "-15m" if mode == "live" else "-30d"
    
    if mode == "live":
        query = f'''
        from(bucket: "{INFLUXDB_BUCKET}")
          |> range(start: {time_range})
          |> filter(fn: (r) => r["_measurement"] == "iot_data")
          |> filter(fn: (r) => r["problem_id"] == "{project}")
          |> filter(fn: (r) => r["takim_no"] == "{team}")
          |> filter(fn: (r) => r["_field"] == "{field}")
          |> aggregateWindow(every: 5s, fn: last, createEmpty: false)
          |> yield(name: "last")
        '''
    else:
        # For historical data, return up to the last 200 points to ensure we always have data to chart
        query = f'''
        from(bucket: "{INFLUXDB_BUCKET}")
          |> range(start: {time_range})
          |> filter(fn: (r) => r["_measurement"] == "iot_data")
          |> filter(fn: (r) => r["problem_id"] == "{project}")
          |> filter(fn: (r) => r["takim_no"] == "{team}")
          |> filter(fn: (r) => r["_field"] == "{field}")
          |> tail(n: 200)
          |> yield(name: "last")
        '''
    try:
        tables = query_api.query(query, org=INFLUXDB_ORG)
        data = []
        for table in tables:
            for record in table.records:
                data.append({"time": record.get_time().isoformat(), "value": record.get_value()})
        return {"data": data}
    except Exception as e:
        return {"error": str(e), "data": []}

@app.get("/api/analyze")
def analyze_data(project: str = Query(...), team: str = Query(None), field: str = Query(...), mode: str = Query("live"), user_query: str = Query(None)):
    if not GEMINI_API_KEY:
        return {"analysis": "AI entegrasyonu için GEMINI_API_KEY ortam değişkeni ayarlanmamış."}
    
    time_range = "-15m" if mode == "live" else "-30d"
    limit = 30 if mode == "live" else 100
    
    team_filter = f'|> filter(fn: (r) => r["takim_no"] == "{team}")' if team else ""
    query = f'''
    from(bucket: "{INFLUXDB_BUCKET}")
      |> range(start: {time_range})
      |> filter(fn: (r) => r["_measurement"] == "iot_data")
      |> filter(fn: (r) => r["problem_id"] == "{project}")
      {team_filter}
      |> filter(fn: (r) => r["_field"] == "{field}")
      |> tail(n: {limit})
    '''
    try:
        tables = query_api.query(query, org=INFLUXDB_ORG)
        data_points = []
        for table in tables:
            for record in table.records:
                val = record.get_value()
                data_points.append(f"{record.get_time().strftime('%H:%M:%S')} -> {val}")
        
        if not data_points:
            return {"analysis": "Analiz yapmak için yeterli veri bulunamadı."}
            
        # Prompt oluştur
        if mode == "live":
            time_context = "Son 15 Dakika (Canlı Akış)"
            analysis_focus = "Anlık sıçramalara (spike), sensör gürültüsüne ve saniyelik/dakikalık stabilitelere odaklan."
        else:
            time_context = "Son 30 Gün (Geçmiş Veriler)"
            analysis_focus = "Genel trendlere, periyodik döngülere, ortalamalara ve uzun süreli kalıcı anomalilere odaklan."

        system_persona = (
            "Sen uzman bir IoT sistemleri analisti ve veri mühendisisin. Doğal, net ve robotik olmayan bir dille Türkçe cevap ver.\n"
            "Cevaplarında Markdown formatı (kalın yazılar, listeler, satır içi kod) kullan.\n"
            "KURAL 1: Eğer saniyeler veya dakikalar içinde fiziksel olarak imkansız devasa dalgalanmalar (örneğin nemin aniden 20'den 80'e fırlayıp inmesi) görüyorsan, 'toprak kurudu/ıslandı' gibi sahte fiziksel hikayeler UYDURMA. "
            "Bunun net bir şekilde hatalı sensör okuması (gürültü/noise) veya sistemin sentetik test (simülasyon) verisi ürettiğini belirt.\n"
            f"KURAL 2: Verilerin toplandığı zaman aralığı: {time_context}. {analysis_focus}\n"
            "KURAL 3: Sistem stabil görünüyorsa lafı uzatmadan 'Sistem stabil çalışıyor.' de ve istatistiksel bir özet ver. "
            "Eğer gerçek bir anomali tespit edersen doğrudan sorunu ve olası nedenini kısa ve net bir şekilde belirt.\n\n"
        )

        if user_query:
            prompt = (
                f"{system_persona}Kullanıcının sorusu: '{user_query}'\n"
                f"'{project}' projesi '{field}' sensörüne ait en güncel veriler: "
                + ", ".join(data_points)
            )
        else:
            prompt = (
                f"{system_persona}'{project}' projesi '{field}' sensöründen gelen son veriler: "
                + ", ".join(data_points) +
                "\nBu verilere göre kısa ve profesyonel bir analiz yap."
            )
        
        # Modeli başlat (İlk istekte API'den çekilir, sonraki isteklerde önbellekten anında kullanılır)
        model_name = get_best_model()
        model = genai.GenerativeModel(model_name)
        # Yaratıcılığı düşürüp (temperature=0.2) mühendislik/mantık odaklı hale getiriyoruz
        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(temperature=0.2)
        )
        
        # Sadece modelin saf cevabını dön
        return {"analysis": response.text.strip()}
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "Quota" in error_msg:
            return {
                "error": error_msg, 
                "analysis": "Sistem API ücretsiz kullanım kotasına ulaşıldı (dakikada 5 istek). Lütfen 45-60 saniye bekledikten sonra tekrar sorunuz. ⏳"
            }
        return {"error": error_msg, "analysis": f"Analiz sırasında hata oluştu: {error_msg}"}

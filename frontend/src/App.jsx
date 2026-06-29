import React, { useState, useEffect, useRef, useCallback, useMemo } from 'react'
import ReactECharts from 'echarts-for-react'
import ReactMarkdown from 'react-markdown'
import './index.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

function App() {
  const [mode, setMode] = useState('live') // 'live' | 'historical'
  
  const [projects, setProjects] = useState([])
  const [teams, setTeams] = useState([])
  const [fields, setFields] = useState([])
  
  const [selectedProject, setSelectedProject] = useState('')
  const [selectedTeam, setSelectedTeam] = useState('')
  const [selectedField, setSelectedField] = useState('')
  
  const [chartData, setChartData] = useState([])
  const [chatHistory, setChatHistory] = useState([
    { role: 'system', text: 'Merhabalar! Ben sistem analiz yapay zekasıyım. Aşağıdaki hazır sorulardan birini seçebilir veya kendi sorunuzu yazabilirsiniz.' }
  ])
  const [chatInput, setChatInput] = useState('')
  const [aiLoading, setAiLoading] = useState(false)
  const [lastUpdate, setLastUpdate] = useState(null)
  
  const [transmissionRate, setTransmissionRate] = useState(null)
  const [pollingIntervalMs, setPollingIntervalMs] = useState(5000)
  const [isRefreshing, setIsRefreshing] = useState(false)
  const timeoutRef = useRef(null)
  const chatWindowRef = useRef(null)
  const chartRef = useRef(null)

  // Mode değiştiğinde seçimleri sıfırla
  useEffect(() => {
    setSelectedProject('')
    setSelectedTeam('')
    setSelectedField('')
    setChartData([])
    setChatHistory([
      { role: 'system', text: 'Merhabalar! Ben sistem analiz yapay zekasıyım. Aşağıdaki hazır sorulardan birini seçebilir veya kendi sorunuzu yazabilirsiniz.' }
    ])
    setTransmissionRate(null)
  }, [mode])

  // Dropdown listelerini getir
  const fetchDropdowns = useCallback(() => {
    fetch(`${API_URL}/api/projects?mode=${mode}`)
      .then(res => res.json())
      .then(data => {
        setProjects(data.projects || [])
        if (selectedProject && !data.projects?.includes(selectedProject)) setSelectedProject('')
      })
      .catch(err => console.error(err))

    if (selectedProject) {
      fetch(`${API_URL}/api/teams?project=${selectedProject}&mode=${mode}`)
        .then(res => res.json())
        .then(data => {
          setTeams(data.teams || [])
          if (selectedTeam && !data.teams?.includes(selectedTeam)) setSelectedTeam('')
        })
        .catch(err => console.error(err))
    }

    if (selectedProject && selectedTeam) {
      fetch(`${API_URL}/api/fields?project=${selectedProject}&team=${selectedTeam}&mode=${mode}`)
        .then(res => res.json())
        .then(data => {
          setFields(data.fields || [])
          if (selectedField && !data.fields?.includes(selectedField)) setSelectedField('')
        })
        .catch(err => console.error(err))
    }
  }, [mode, selectedProject, selectedTeam, selectedField])

  // İlk yüklemede ve filtreler değiştiğinde dropdownları çek
  useEffect(() => {
    fetchDropdowns()
  }, [fetchDropdowns])

  // Canlı modda bağlanan/kopan cihazları tespit için dropdownları periyodik yenile
  useEffect(() => {
    if (mode === 'live') {
      const id = setInterval(fetchDropdowns, 10000)
      return () => clearInterval(id)
    }
  }, [mode, fetchDropdowns])

  // Grafik verisini getir
  const fetchData = useCallback(() => {
    if (!selectedProject || !selectedTeam || !selectedField) return Promise.resolve()
    
    // Tarayıcı önbelleğini engellemek için anlık zaman damgası ekliyoruz
    const cacheBuster = `&t=${Date.now()}`
    
    return fetch(`${API_URL}/api/data?project=${selectedProject}&team=${selectedTeam}&field=${selectedField}&mode=${mode}${cacheBuster}`, {
      cache: 'no-store'
    })
      .then(res => res.json())
      .then(data => {
        const formatted = (data.data || []).map(d => {
          let numValue = 0;
          if (typeof d.value === 'number') {
            numValue = d.value;
          } else if (typeof d.value === 'string') {
            const lowerVal = d.value.toLowerCase();
            if (lowerVal === 'acik' || lowerVal === 'aktif') numValue = 1;
            else if (lowerVal === 'kapali' || lowerVal === 'pasif' || lowerVal === 'beklemede') numValue = 0;
            else if (lowerVal === 'hata') numValue = -1;
            else numValue = parseFloat(d.value) || 0;
          }
          
          const dateObj = new Date(d.time);
          // Historical modda tarih bilgisini de ekle
          const timeStr = mode === 'historical' 
            ? `${dateObj.toLocaleDateString('tr-TR')} ${dateObj.toLocaleTimeString('tr-TR')}`
            : dateObj.toLocaleTimeString('tr-TR');

          return {
            time: timeStr,
            value: numValue,
            rawValue: d.value,
            rawTime: isNaN(dateObj.getTime()) ? Date.now() : dateObj.getTime()
          };
        })
        
        setChartData(formatted)
        setLastUpdate(new Date().toLocaleTimeString('tr-TR'))

        // Veri Gönderim Süresi (Transmission Rate) Hesaplaması
        if (formatted.length >= 2) {
          // İlk ve ikinci veri arasındaki süreyi hesapla (sondan birinci ve ikinci)
          const latest = formatted[formatted.length - 1];
          const previous = formatted[formatted.length - 2];
          const diffMs = latest.rawTime - previous.rawTime;
          
          if (diffMs > 0 && diffMs < 60000) {
            const diffSec = (diffMs / 1000).toFixed(1);
            setTransmissionRate(diffSec);
            
            // Eğer live modundaysak, polling süresini de dinamik olarak buna sabitle
            if (mode === 'live') {
              setPollingIntervalMs(Math.max(1000, Math.min(10000, diffMs)));
            }
          }
        }
      })
      .catch(err => console.error('Data fetch error:', err))
  }, [selectedProject, selectedTeam, selectedField, mode])

  const handleRefresh = () => {
    setIsRefreshing(true)
    fetchData().finally(() => {
      setTimeout(() => setIsRefreshing(false), 500) // Animasyon için ufak gecikme
    })
  }

  // Veri çekme döngüsü
  useEffect(() => {
    fetchData()
    
    if (mode === 'live') {
      const loop = () => {
        timeoutRef.current = setTimeout(() => {
          fetchData()
          loop()
        }, pollingIntervalMs)
      }
      loop()
      
      return () => {
        if (timeoutRef.current) clearTimeout(timeoutRef.current)
      }
    }
  }, [fetchData, mode, pollingIntervalMs])

  // AI Analizi Başlat
  const handleAnalyze = (queryText) => {
    if (!selectedProject || !selectedField) return
    
    // Kullanıcı mesajını ekle
    setChatHistory(prev => [...prev, { role: 'user', text: queryText || 'Genel bir analiz yapar mısın?' }])
    setAiLoading(true)
    
    const teamParam = selectedTeam ? `&team=${selectedTeam}` : ''
    const queryParam = queryText ? `&user_query=${encodeURIComponent(queryText)}` : ''
    
    fetch(`${API_URL}/api/analyze?project=${selectedProject}${teamParam}&field=${selectedField}&mode=${mode}${queryParam}`)
      .then(res => res.json())
      .then(data => {
        setChatHistory(prev => [...prev, { role: 'ai', text: data.analysis || 'Analiz yapılamadı.' }])
        setAiLoading(false)
      })
      .catch(() => {
        setChatHistory(prev => [...prev, { role: 'system', text: 'AI servisine bağlanılamadı.' }])
        setAiLoading(false)
      })
  }

  const handleSendMessage = () => {
    if (!chatInput.trim()) return
    handleAnalyze(chatInput.trim())
    setChatInput('')
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') {
      handleSendMessage()
    }
  }

  // Dinamik Hazır Sorular (Suggestions)
  const suggestions = selectedProject && selectedField ? [
    `"${selectedProject}" için son "${selectedField}" verilerinde anomali var mı?`,
    `Bu "${selectedField}" değerlerine göre sistemin genel sağlık durumu nasıl?`,
    `Gelecek 1 saat için bu "${selectedField}" verilerine dayanarak ne öngörüyorsun?`
  ] : []

  // Chat penceresini otomatik aşağı kaydır
  useEffect(() => {
    if (chatWindowRef.current) {
      chatWindowRef.current.scrollTop = chatWindowRef.current.scrollHeight
    }
  }, [chatHistory, aiLoading])

  const latestEntry = chartData.length > 0 ? chartData[chartData.length - 1] : null
  const latestValue = latestEntry ? (latestEntry.rawValue ?? latestEntry.value) : '—'

  const chartOptions = useMemo(() => {
    const isLive = mode === 'live'
    const color = isLive ? '#10b981' : '#6366f1'

    return {
      tooltip: {
        trigger: 'axis',
        backgroundColor: 'rgba(255, 255, 255, 0.95)',
        borderColor: 'rgba(0,0,0,0.05)',
        textStyle: { color: '#0f172a', fontFamily: 'Inter', fontSize: 12 },
        axisPointer: { type: 'line', lineStyle: { color: 'rgba(0,0,0,0.1)' } }
      },
      grid: {
        left: 10,
        right: 20,
        bottom: 20,
        top: 20,
        containLabel: true
      },
      xAxis: {
        type: 'time',
        boundaryGap: false,
        axisLine: { show: false },
        axisTick: { show: false },
        splitLine: { show: false },
        axisLabel: { color: '#64748b', fontFamily: 'Inter', fontSize: 11, hideOverlap: true }
      },
      yAxis: {
        type: 'value',
        scale: true,
        splitLine: { show: true, lineStyle: { type: 'dashed', color: 'rgba(0,0,0,0.05)' } },
        axisLabel: { color: '#64748b', fontFamily: 'Inter', fontSize: 11 },
        axisLine: { show: false },
        axisTick: { show: false }
      },
      dataZoom: [
        {
          type: 'inside',
          xAxisIndex: 0,
          filterMode: 'none',
          // Sadece CTRL tuşuna basılıyken veya trackpad üzerinde pinch (çimdik) hareketiyle yakınlaştırma
          zoomOnMouseWheel: 'ctrl',
          // Tıklayıp sürükleyerek kaydırma
          moveOnMouseMove: true,
          // Trackpad iki parmakla sağa/sola veya yukarı/aşağı kaydırmayı desteklemek için
          moveOnMouseWheel: true,
          preventDefaultMouseMove: false,
          // Yakınlaştırma sınırları: Ekranda verinin en az %5'i görünmeli (aşırı yakınlaşmayı engeller)
          minSpan: 10,
          maxSpan: 100
        }
      ],
      series: [
        {
          name: selectedField || 'Değer',
          type: 'line',
          smooth: true,
          symbol: 'none',
          sampling: 'lttb',
          itemStyle: { color: color },
          lineStyle: { width: 2 },
          areaStyle: {
            color: {
              type: 'linear',
              x: 0, y: 0, x2: 0, y2: 1,
              colorStops: [
                { offset: 0, color: isLive ? 'rgba(16, 185, 129, 0.4)' : 'rgba(99, 102, 241, 0.4)' },
                { offset: 1, color: isLive ? 'rgba(16, 185, 129, 0.05)' : 'rgba(99, 102, 241, 0.05)' }
              ]
            }
          },
          data: chartData.map(d => [d.rawTime, d.value])
        }
      ],
      animation: mode === 'historical'
    }
  }, [chartData, mode, selectedField])

  // Referans kullanarak grafiği sıfırlama işlemi (ECharts instance alınarak yapılabilir)
  const echartsRef = useRef(null)
  const handleResetZoom = () => {
    if (echartsRef.current) {
      echartsRef.current.getEchartsInstance().dispatchAction({
        type: 'dataZoom',
        start: 0,
        end: 100
      })
    }
  }

  return (
    <div className="app-layout">
      {/* Sidebar / Navbar */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">🌐</div>
          <div className="brand-text">
            <h1>IoT Dashboard</h1>
            <p>Akıllı Yönetim Merkezi</p>
          </div>
        </div>

        <div className="mode-toggle">
          <button 
            className={`mode-btn ${mode === 'live' ? 'active live' : ''}`}
            onClick={() => setMode('live')}
          >
            <div className="pulse-indicator"></div>
            Canlı Veri
          </button>
          <button 
            className={`mode-btn ${mode === 'historical' ? 'active historical' : ''}`}
            onClick={() => setMode('historical')}
          >
            <i className="icon">⏳</i> Geçmiş
          </button>
        </div>

        <div className="filters-section">
          <h3>Filtreleme</h3>
          <div className="input-group">
            <label>Proje</label>
            <select value={selectedProject} onChange={e => setSelectedProject(e.target.value)}>
              <option value="">Seçiniz...</option>
              {projects.map(p => <option key={p} value={p}>{p}</option>)}
            </select>
          </div>

          <div className="input-group">
            <label>Takım</label>
            <select value={selectedTeam} onChange={e => setSelectedTeam(e.target.value)} disabled={!selectedProject}>
              <option value="">Seçiniz...</option>
              {teams.map(t => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>

          <div className="input-group">
            <label>Sensör (Field)</label>
            <select value={selectedField} onChange={e => setSelectedField(e.target.value)} disabled={!selectedTeam}>
              <option value="">Seçiniz...</option>
              {fields.map(f => <option key={f} value={f}>{f}</option>)}
            </select>
          </div>
        </div>

        <div className="system-status">
          <div className="status-header">Sistem Durumu</div>
          <div className="status-item">
            <span>Aktif Proje Sayısı</span>
            <strong>{projects.length}</strong>
          </div>
          <div className="status-item">
            <span>Algılanan Sensör</span>
            <strong>{fields.length}</strong>
          </div>
          <div className="status-item">
            <span>Son Güncelleme</span>
            <strong>{lastUpdate || '—'}</strong>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="main-board">
        {/* Top Info Cards */}
        <div className="info-cards">
          <div className="glass-card info-card">
            <div className="info-icon primary">📡</div>
            <div className="info-content">
              <h4>Bağlantı Modu</h4>
              <h2>{mode === 'live' ? 'Anlık Akış' : 'Arşiv'}</h2>
            </div>
          </div>
          <div className="glass-card info-card">
            <div className="info-icon success">💡</div>
            <div className="info-content">
              <h4>Son Okunan Değer</h4>
              <h2>{typeof latestValue === 'number' ? latestValue.toFixed(2) : latestValue}</h2>
            </div>
          </div>
          <div className="glass-card info-card">
            <div className="info-icon warning">⏱️</div>
            <div className="info-content">
              <h4>Veri Gönderim Periyodu</h4>
              <h2>{transmissionRate ? `${transmissionRate} sn` : '—'}</h2>
            </div>
          </div>
        </div>

        <div className="dashboard-grid">
          {/* Chart Section */}
          <div className="glass-card chart-panel">
            <div className="panel-header" style={{ alignItems: 'flex-start' }}>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '4px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                  <h3 style={{ margin: 0 }}>{selectedField ? `${selectedField} Akışı` : 'Sensör İzleme Grafiği'}</h3>
                  <span className={`badge ${mode}`}>{mode === 'live' ? 'Canlı' : 'Geçmiş'}</span>
                </div>
              </div>
              <div style={{ display: 'flex', gap: '8px' }}>
                <button 
                  className="btn-refresh" 
                  onClick={handleResetZoom} 
                  disabled={!selectedField || chartData.length === 0}
                  style={{ padding: '6px 12px', fontSize: '11px' }}
                >
                  🔍 Yakınlaştırmayı Sıfırla
                </button>
              </div>
            </div>
            
            <div className="chart-body">
              {chartData.length > 0 ? (
                <div className="chart-wrapper">
                  <ReactECharts 
                    ref={echartsRef}
                    option={chartOptions} 
                    style={{ height: '100%', width: '100%' }} 
                    notMerge={false}
                    lazyUpdate={true}
                  />
                </div>
              ) : (
                <div className="empty-state">
                  <div className="empty-icon">📊</div>
                  <p>Lütfen sol taraftan proje, takım ve sensör seçimi yapın.</p>
                </div>
              )}
            </div>
            {mode === 'historical' && (
              <div className="refresh-area">
                <button 
                  className="btn-refresh" 
                  onClick={handleRefresh} 
                  disabled={!selectedField || isRefreshing}
                  style={{ opacity: isRefreshing ? 0.7 : 1 }}
                >
                  {isRefreshing ? '🔄 Yenileniyor...' : '🔄 Verileri Yenile'}
                </button>
              </div>
            )}
          </div>

          {/* AI Chat Panel */}
          <div className="glass-card ai-chat-panel">
            <div className="panel-header ai-header">
              <div className="ai-title-group">
                <div className="ai-avatar">🤖</div>
                <div>
                  <h3>AI Sistem Analisti</h3>
                </div>
              </div>
            </div>

            <div className="chat-window" ref={chatWindowRef}>
              {chatHistory.map((msg, index) => (
                <div key={index} className={`chat-message ${msg.role}`}>
                  <div className="message-bubble" style={{
                    background: msg.role === 'user' ? 'var(--primary-color)' : 'var(--bg-card)',
                    color: msg.role === 'user' ? 'white' : 'var(--text-color)',
                    padding: '12px 16px',
                    borderRadius: '12px',
                    border: msg.role === 'ai' ? '1px solid rgba(0,0,0,0.05)' : 'none',
                    maxWidth: '85%',
                    alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start',
                    boxShadow: '0 2px 4px -1px rgba(0,0,0,0.05)',
                    fontSize: '13px',
                    lineHeight: '1.5'
                  }}>
                    {msg.role === 'ai' ? (
                      <div className="markdown-body">
                        <ReactMarkdown>{msg.text}</ReactMarkdown>
                      </div>
                    ) : (
                      msg.text
                    )}
                  </div>
                </div>
              ))}
              
              {aiLoading && (
                <div className="chat-message ai typing">
                  Düşünüyor<span>.</span><span>.</span><span>.</span>
                </div>
              )}
            </div>

            {/* Chat Input & Suggestions */}
            <div className="chat-input-area">
              {suggestions.length > 0 && (
                <div className="chat-suggestions">
                  {suggestions.map((sug, idx) => (
                    <button key={idx} className="suggestion-chip" onClick={() => handleAnalyze(sug)} disabled={aiLoading}>
                      {sug}
                    </button>
                  ))}
                </div>
              )}
              <div className="chat-input-box">
                <input 
                  type="text" 
                  placeholder="Yapay zekaya soru sorun..." 
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  disabled={!selectedField || aiLoading}
                />
                <button className="btn-send" onClick={handleSendMessage} disabled={!selectedField || aiLoading || !chatInput.trim()}>
                  ➤
                </button>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}

export default App

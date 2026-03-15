<template>
  <div class="app-container">
    <!-- Sidebar -->
    <aside class="sidebar">
      <div class="sidebar-header">
        <div class="logo">
          <div class="logo-icon">Т</div>
          Таганрог
        </div>
      </div>
      <ul class="nav-menu">
        <li 
          class="nav-item" 
          :class="{ active: currentTab === 'requests' }"
          @click="currentTab = 'requests'"
        >
          <svg class="nav-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2"/>
          </svg>
          Заявки
        </li>
        <li 
          class="nav-item" 
          :class="{ active: currentTab === 'map' }"
          @click="currentTab = 'map'"
        >
          <svg class="nav-icon" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 20l-5.447-2.724A1 1 0 013 16.382V5.618a1 1 0 011.447-.894L9 7m0 13l6-3m-6 3V7m6 10l4.553 2.276A1 1 0 0021 18.382V7.618a1 1 0 00-.553-.894L15 4m0 13V4m0 0L9 7"/>
          </svg>
          Карта
        </li>
      </ul>
    </aside>
    
    <!-- Main Content -->
    <main class="main-content">
      <!-- Requests Tab -->
      <div v-show="currentTab === 'requests'">
        <div class="page-header">
          <h1 class="page-title">Управление заявками</h1>
        </div>

        <!-- Error Banner -->
        <div v-if="error" class="error-banner">
          <span class="error-banner-icon">⚠️</span>
          <span class="error-banner-text">{{ error }}</span>
          <button class="error-banner-btn" @click="loadInitiatives">Повторить</button>
        </div>
        
        <!-- Stats -->
        <div class="stats-grid">
          <div class="stat-card total">
            <div class="stat-label">Всего заявок</div>
            <div class="stat-value">{{ stats.total }}</div>
          </div>
          <div class="stat-card review">
            <div class="stat-label">На рассмотрении</div>
            <div class="stat-value">{{ stats.red }}</div>
          </div>
          <div class="stat-card progress">
            <div class="stat-label">В работе</div>
            <div class="stat-value">{{ stats.yellow }}</div>
          </div>
          <div class="stat-card done">
            <div class="stat-label">Выполнено</div>
            <div class="stat-value">{{ stats.green }}</div>
          </div>
        </div>
        
        <!-- Filter Bar -->
        <div class="filter-bar">
          <div class="filter-group">
            <span class="filter-label">Статус:</span>
            <select class="filter-select" v-model="filters.status">
              <option value="">Все статусы</option>
              <option value="RED">На рассмотрении</option>
              <option value="YELLOW">В работе</option>
              <option value="GREEN">Выполнено</option>
            </select>
          </div>
          <div class="filter-group">
            <span class="filter-label">Категория:</span>
            <select class="filter-select" v-model="filters.category">
              <option value="">Все категории</option>
              <option v-for="cat in categories" :key="cat" :value="cat">{{ cat }}</option>
            </select>
          </div>
          <input 
            type="text" 
            class="search-input" 
            v-model="filters.search" 
            placeholder="Поиск по названию..."
          >
          <button class="refresh-btn" @click="loadInitiatives">
            <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
            </svg>
            Обновить
          </button>
        </div>
        
        <!-- Table -->
        <div class="table-container">
          <div v-if="loading" class="loading-overlay">
            <div class="spinner"></div>
            Загрузка...
          </div>
          <div v-else-if="filteredInitiatives.length === 0" class="empty-state">
            <div class="empty-icon">📋</div>
            <p>Заявок не найдено</p>
          </div>
          <table v-else class="initiatives-table">
            <thead>
              <tr>
                <th>Заявка</th>
                <th>Категория</th>
                <th>Статус</th>
                <th>Автор</th>
                <th>Дата</th>
                <th>Действия</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in filteredInitiatives" :key="item.id">
                <td>
                  <div class="initiative-title">{{ item.title }}</div>
                  <div class="initiative-desc">{{ item.description || 'Без описания' }}</div>
                </td>
                <td>
                  <span class="category-tag" v-if="item.category">{{ item.category }}</span>
                  <span v-else style="color: #9ca3af;">—</span>
                </td>
                <td>
                  <span :class="['status-badge', item.status.toLowerCase()]">
                    <span class="status-dot"></span>
                    {{ getStatusText(item.status) }}
                  </span>
                </td>
                <td>{{ item.author_name }}</td>
                <td class="date-text">{{ formatDate(item.created_at) }}</td>
                <td>
                  <select 
                    class="action-select" 
                    :value="item.status" 
                    @change="changeStatus(item.id, $event.target.value)"
                  >
                    <option value="RED">На рассмотрении</option>
                    <option value="YELLOW">В работе</option>
                    <option value="GREEN">Выполнено</option>
                  </select>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Map Tab -->
      <div v-show="currentTab === 'map'" class="map-tab">
        <div class="page-header">
          <h1 class="page-title">Карта инициатив</h1>
          <button class="refresh-btn" @click="loadMapData">
            <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
            </svg>
            Обновить
          </button>
        </div>

        <!-- Map Error -->
        <div v-if="mapError" class="error-banner">
          <span class="error-banner-icon">⚠️</span>
          <span class="error-banner-text">{{ mapError }}</span>
          <button class="error-banner-btn" @click="loadMapData">Повторить</button>
        </div>

        <!-- Map Container -->
        <div class="map-container">
          <div v-if="mapLoading" class="loading-overlay">
            <div class="spinner"></div>
            Загрузка карты...
          </div>
          <div ref="mapContainer" class="map-view"></div>
        </div>

        <!-- Map Legend -->
        <div class="map-legend">
          <h3>Легенда</h3>
          <div class="legend-item">
            <span class="legend-marker red"></span>
            <span>На рассмотрении</span>
          </div>
          <div class="legend-item">
            <span class="legend-marker yellow"></span>
            <span>В работе</span>
          </div>
          <div class="legend-item">
            <span class="legend-marker green"></span>
            <span>Выполнено</span>
          </div>
        </div>
      </div>
    </main>
  </div>
  
  <!-- Notification -->
  <div v-if="notification" :class="['notification', notification.type]">
    {{ notification.message }}
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick } from 'vue'
import { initiativesApi } from './services/api.js'
import dayjs from 'dayjs'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'

// State
const initiatives = ref([])
const loading = ref(true)
const error = ref(null)
const notification = ref(null)
const currentTab = ref('requests')

// Map state
const mapContainer = ref(null)
const map = ref(null)
const mapLoading = ref(false)
const mapError = ref(null)
const mapMarkers = ref([])

const filters = ref({
  status: '',
  category: '',
  search: ''
})

const categories = ref([])

// Stats computed
const stats = computed(() => {
  const items = initiatives.value
  return {
    total: items.length,
    red: items.filter(i => i.status === 'RED').length,
    yellow: items.filter(i => i.status === 'YELLOW').length,
    green: items.filter(i => i.status === 'GREEN').length
  }
})

// Filtered initiatives
const filteredInitiatives = computed(() => {
  let result = initiatives.value
  
  if (filters.value.status) {
    result = result.filter(i => i.status === filters.value.status)
  }
  
  if (filters.value.category) {
    result = result.filter(i => i.category === filters.value.category)
  }
  
  if (filters.value.search) {
    const search = filters.value.search.toLowerCase()
    result = result.filter(i => 
      i.title.toLowerCase().includes(search) ||
      (i.description && i.description.toLowerCase().includes(search))
    )
  }
  
  return result
})

// Load initiatives with error handling
const loadInitiatives = async () => {
  loading.value = true
  error.value = null
  
  try {
    console.log('Loading initiatives from API...')
    const data = await initiativesApi.getAll()
    console.log('Received initiatives:', data.length)
    
    initiatives.value = data
    
    // Extract unique categories
    const cats = new Set()
    data.forEach(i => {
      if (i.category) cats.add(i.category)
    })
    categories.value = Array.from(cats).sort()
    
  } catch (err) {
    console.error('Error loading initiatives:', err)
    error.value = `Ошибка загрузки заявок: ${err.message}`
    showNotification('Ошибка загрузки заявок', 'error')
  } finally {
    loading.value = false
  }
}

// Load map data and initialize map
const loadMapData = async () => {
  if (!mapContainer.value) return
  
  mapLoading.value = true
  mapError.value = null
  
  try {
    // Get initiatives with coordinates
    const data = await initiativesApi.getAll()
    const initiativesWithCoords = data.filter(i => i.lat && i.lon)
    
    console.log('Initiatives with coords:', initiativesWithCoords.length)
    
    // Initialize or update map
    if (!map.value) {
      initMap(initiativesWithCoords)
    } else {
      updateMarkers(initiativesWithCoords)
    }
    
  } catch (err) {
    console.error('Error loading map data:', err)
    mapError.value = `Ошибка загрузки данных: ${err.message}`
  } finally {
    mapLoading.value = false
  }
}

// Initialize map
const initMap = (initiatives) => {
  // Clear existing markers
  mapMarkers.value.forEach(m => m.remove())
  mapMarkers.value = []
  
  map.value = new maplibregl.Map({
    container: mapContainer.value,
    style: {
      version: 8,
      sources: {
        'mbtiles': {
          type: 'raster',
          tiles: ['/tiles/styles/basic-preview/{z}/{x}/{y}.png'],
          tileSize: 256,
          attribution: '© OpenStreetMap contributors'
        }
      },
      layers: [{
        id: 'mbtiles',
        type: 'raster',
        source: 'mbtiles',
        minzoom: 0,
        maxzoom: 19
      }]
    },
    center: [38.9, 47.2], // Taganrog coordinates
    zoom: 12
  })

  map.value.on('load', () => {
    updateMarkers(initiatives)
  })
}

// Update markers on map
const updateMarkers = (initiatives) => {
  if (!map.value) return
  
  // Remove old markers
  mapMarkers.value.forEach(m => m.remove())
  mapMarkers.value = []
  
  // Add new markers
  initiatives.forEach(initiative => {
    const el = document.createElement('div')
    el.className = `map-marker ${initiative.status.toLowerCase()}`
    
    const popup = new maplibregl.Popup({ offset: 25 })
      .setHTML(`
        <div class="popup-content">
          <h4>${initiative.title}</h4>
          <p>${initiative.description || 'Без описания'}</p>
          <span class="popup-status ${initiative.status.toLowerCase()}">${getStatusText(initiative.status)}</span>
        </div>
      `)
    
    const marker = new maplibregl.Marker(el)
      .setLngLat([initiative.lon, initiative.lat])
      .setPopup(popup)
      .addTo(map.value)
    
    mapMarkers.value.push(marker)
  })
  
  // Fit bounds if there are markers
  if (initiatives.length > 0) {
    const bounds = initiatives.reduce((bounds, initiative) => {
      return bounds.extend([initiative.lon, initiative.lat])
    }, new maplibregl.LngLatBounds())
    
    map.value.fitBounds(bounds, { padding: 50 })
  }
}

// Change status
const changeStatus = async (id, newStatus) => {
  try {
    const initiative = initiatives.value.find(i => i.id === id)
    if (!initiative) return
    
    await initiativesApi.updateStatus(id, newStatus, initiative)
    
    // Update local state
    initiative.status = newStatus
    showNotification('Статус успешно обновлён', 'success')
    
    // Update map markers if on map tab
    if (currentTab.value === 'map' && map.value) {
      loadMapData()
    }
    
  } catch (err) {
    console.error('Error updating status:', err)
    showNotification('Ошибка обновления статуса', 'error')
  }
}

// Helper functions
const getStatusText = (status) => {
  const map = {
    'RED': 'На рассмотрении',
    'YELLOW': 'В работе',
    'GREEN': 'Выполнено'
  }
  return map[status] || status
}

const formatDate = (dateStr) => {
  if (!dateStr) return '—'
  return dayjs(dateStr).format('DD.MM.YYYY HH:mm')
}

const showNotification = (message, type) => {
  notification.value = { message, type }
  setTimeout(() => {
    notification.value = null
  }, 3000)
}

// Watch tab changes
watch(currentTab, (newTab) => {
  if (newTab === 'map') {
    nextTick(() => {
      loadMapData()
    })
  }
})

// Load on mount
onMounted(() => {
  loadInitiatives()
})
</script>

<style>
/* Map specific styles */
.map-tab {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 64px);
}

.map-container {
  flex: 1;
  position: relative;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 1px 3px rgba(0,0,0,0.08);
  min-height: 500px;
}

.map-view {
  width: 100%;
  height: 100%;
}

/* Map markers */
.map-marker {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  border: 3px solid white;
  cursor: pointer;
  box-shadow: 0 2px 4px rgba(0,0,0,0.3);
  transition: transform 0.2s;
}

.map-marker:hover {
  transform: scale(1.2);
}

.map-marker.red {
  background: #dc2626;
}

.map-marker.yellow {
  background: #d97706;
}

.map-marker.green {
  background: #059669;
}

/* Map legend */
.map-legend {
  position: absolute;
  bottom: 24px;
  left: 24px;
  background: white;
  padding: 16px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.15);
  z-index: 10;
}

.map-legend h3 {
  font-size: 14px;
  margin-bottom: 12px;
  color: #1a1a2e;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
  font-size: 13px;
  color: #6b7280;
}

.legend-item:last-child {
  margin-bottom: 0;
}

.legend-marker {
  width: 12px;
  height: 12px;
  border-radius: 50%;
}

.legend-marker.red {
  background: #dc2626;
}

.legend-marker.yellow {
  background: #d97706;
}

.legend-marker.green {
  background: #059669;
}

/* Popup styles */
.popup-content {
  padding: 8px;
  max-width: 250px;
}

.popup-content h4 {
  margin: 0 0 8px 0;
  font-size: 14px;
  font-weight: 600;
  color: #1a1a2e;
}

.popup-content p {
  margin: 0 0 8px 0;
  font-size: 13px;
  color: #6b7280;
}

.popup-status {
  display: inline-block;
  padding: 4px 8px;
  border-radius: 4px;
  font-size: 12px;
  font-weight: 500;
}

.popup-status.red {
  background: #fef2f2;
  color: #dc2626;
}

.popup-status.yellow {
  background: #fffbeb;
  color: #d97706;
}

.popup-status.green {
  background: #ecfdf5;
  color: #059669;
}
</style>

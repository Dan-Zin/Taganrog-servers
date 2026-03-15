import axios from 'axios'

const API_URL = '/api/initiatives'

// Create axios instance with better error handling
const apiClient = axios.create({
  baseURL: API_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// Request interceptor for debugging
apiClient.interceptors.request.use(
  (config) => {
    console.log(`[API] ${config.method?.toUpperCase()} ${config.url}`)
    return config
  },
  (error) => {
    console.error('[API] Request error:', error)
    return Promise.reject(error)
  }
)

// Response interceptor for error handling
apiClient.interceptors.response.use(
  (response) => {
    console.log(`[API] Response ${response.status}:`, response.data)
    return response
  },
  (error) => {
    console.error('[API] Response error:', error.message)
    if (error.response) {
      console.error('[API] Status:', error.response.status)
      console.error('[API] Data:', error.response.data)
    } else if (error.request) {
      console.error('[API] No response received - backend might be down')
    }
    return Promise.reject(error)
  }
)

export const initiativesApi = {
  /**
   * Get all initiatives with optional filters
   */
  async getAll(status = null, category = null) {
    const params = {}
    if (status) params.status = status
    if (category) params.category = category
    
    const response = await apiClient.get('', { params })
    return response.data
  },

  /**
   * Get single initiative by ID
   */
  async getById(id) {
    const response = await apiClient.get(`/${id}`)
    return response.data
  },

  /**
   * Create new initiative
   */
  async create(initiative) {
    const response = await apiClient.post('', initiative)
    return response.data
  },

  /**
   * Update initiative
   */
  async update(id, initiative) {
    const response = await apiClient.put(`/${id}`, initiative)
    return response.data
  },

  /**
   * Delete initiative
   */
  async delete(id) {
    const response = await apiClient.delete(`/${id}`)
    return response.data
  },

  /**
   * Update initiative status
   */
  async updateStatus(id, newStatus, initiative) {
    const updatedData = {
      ...initiative,
      status: newStatus
    }
    return this.update(id, updatedData)
  }
}

export default initiativesApi

import axios from 'axios'
import { io } from 'socket.io-client'

// Token management
const TOKEN_KEY = 'access_token'
const REFRESH_TOKEN_KEY = 'refresh_token'
const USER_KEY = 'user'

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY)
}

export function setRefreshToken(token) {
  if (token) {
    localStorage.setItem(REFRESH_TOKEN_KEY, token)
  } else {
    localStorage.removeItem(REFRESH_TOKEN_KEY)
  }
}

export function getUser() {
  const user = localStorage.getItem(USER_KEY)
  return user ? JSON.parse(user) : null
}

export function setUser(user) {
  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user))
  } else {
    localStorage.removeItem(USER_KEY)
  }
}

export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export function isAuthenticated() {
  return !!getToken()
}

// Create axios instance
const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// Request interceptor - add auth token
api.interceptors.request.use(
  config => {
    const token = getToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => Promise.reject(error)
)

// Response interceptor - handle 401 and token refresh
api.interceptors.response.use(
  response => response,
  async error => {
    const originalRequest = error.config

    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true

      // Try to refresh token
      const refreshToken = getRefreshToken()
      if (refreshToken) {
        try {
          const response = await axios.post('/api/auth/refresh', {
            refresh_token: refreshToken
          })
          const newToken = response.data.access_token
          setToken(newToken)
          originalRequest.headers.Authorization = `Bearer ${newToken}`
          return api(originalRequest)
        } catch (refreshError) {
          // Refresh failed, clear auth and redirect to login
          clearAuth()
          window.location.href = '/login'
          return Promise.reject(refreshError)
        }
      } else {
        // No refresh token, redirect to login
        clearAuth()
        window.location.href = '/login'
      }
    }

    return Promise.reject(error)
  }
)

// Socket.IO client
let socket = null

export function initSocket() {
  if (socket) {
    return socket
  }

  try {
    const token = getToken()
    socket = io({
      path: '/socket.io',
      autoConnect: true,
      transports: ['websocket', 'polling'],
      timeout: 5000,
      reconnection: true,
      reconnectionDelay: 1000,
      reconnectionAttempts: 5,
      // Pass token as query param for authentication
      query: token ? { token } : undefined
    })

    socket.on('connect_error', (error) => {
      console.warn('WebSocket connection error:', error.message)
    })

    socket.on('disconnect', (reason) => {
      console.log('WebSocket disconnected:', reason)
    })

    socket.on('connect', () => {
      console.log('WebSocket connected')
      socket.emit('subscribe_progress')
    })

    socket.on('error', (data) => {
      if (data.message === 'Invalid token') {
        clearAuth()
        window.location.href = '/login'
      }
    })

    socket.on('progress', (data) => {
      console.log('Progress update:', data)
    })

    return socket
  } catch (error) {
    console.error('Failed to initialize WebSocket:', error)
    return null
  }
}

export function getSocket() {
  return socket || initSocket()
}

export function reconnectSocket() {
  closeSocket()
  return initSocket()
}

export function closeSocket() {
  if (socket) {
    socket.disconnect()
    socket = null
  }
}

export default api

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '../services/api'

export const useAuthStore = defineStore('auth', () => {
  const isLoggedIn = ref(false)
  const username = ref('')
  const useCookies = ref(false)

  const status = computed(() => ({
    isLoggedIn: isLoggedIn.value,
    username: username.value,
    useCookies: useCookies.value
  }))

  async function login(credentials) {
    try {
      const response = await api.post('/auth/login', credentials)
      if (response.data.success) {
        await checkStatus()
        return { success: true }
      }
      return { success: false, message: response.data.message }
    } catch (error) {
      return { success: false, message: error.response?.data?.message || '登录失败' }
    }
  }

  async function logout() {
    try {
      await api.post('/auth/logout')
    } catch (error) {
      console.error('Logout error:', error)
    } finally {
      isLoggedIn.value = false
      username.value = ''
      useCookies.value = false
    }
  }

  async function checkStatus() {
    try {
      const response = await api.get('/auth/status')
      isLoggedIn.value = response.data.logged_in
      username.value = response.data.username || ''
      useCookies.value = response.data.use_cookies || false
    } catch (error) {
      isLoggedIn.value = false
    }
  }

  return {
    isLoggedIn,
    username,
    useCookies,
    status,
    login,
    logout,
    checkStatus
  }
})

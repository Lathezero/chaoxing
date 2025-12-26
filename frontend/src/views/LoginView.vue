<template>
  <div class="min-h-[80vh] flex items-center justify-center">
    <div class="bg-white rounded-xl shadow-lg p-8 w-full max-w-md">
      <div class="text-center mb-8">
        <h1 class="text-3xl font-bold text-gray-900">超星学习通自动化工具</h1>
        <p class="text-gray-600 mt-2">Web UI</p>
      </div>

      <div class="space-y-6">
        <!-- Login type toggle -->
        <div class="flex rounded-lg border border-gray-300 p-1">
          <button
            type="button"
            @click="loginType = 'chaoxing'"
            :class="[
              'flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors',
              loginType === 'chaoxing'
                ? 'bg-indigo-600 text-white'
                : 'text-gray-700 hover:bg-gray-100'
            ]"
          >
            超星账号登录
          </button>
          <button
            type="button"
            @click="loginType = 'admin'"
            :class="[
              'flex-1 py-2 px-4 rounded-md text-sm font-medium transition-colors',
              loginType === 'admin'
                ? 'bg-indigo-600 text-white'
                : 'text-gray-700 hover:bg-gray-100'
            ]"
          >
            管理员登录
          </button>
        </div>

        <form @submit.prevent="handleLogin" class="space-y-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              {{ loginType === 'chaoxing' ? '超星账号' : '管理员用户名' }}
            </label>
            <input
              v-model="username"
              type="text"
              required
              class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              :placeholder="loginType === 'chaoxing' ? '请输入超星账号' : '请输入管理员用户名'"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">密码</label>
            <input
              v-model="password"
              type="password"
              required
              class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              placeholder="请输入密码"
            />
          </div>
          <button
            type="submit"
            :disabled="loading"
            class="w-full py-3 bg-indigo-600 text-white rounded-lg font-medium hover:bg-indigo-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
          >
            {{ loading ? '登录中...' : '登录' }}
          </button>
        </form>

        <!-- Info message -->
        <div class="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <p class="text-sm text-blue-800">
            {{ loginType === 'chaoxing'
              ? '使用超星学习通账号直接登录。如无法登录，请联系管理员添加账号。'
              : '管理员用于管理超星账号和查看所有用户的学习进度。' }}
          </p>
        </div>

        <!-- Error message -->
        <div v-if="error" class="bg-red-50 border border-red-200 rounded-lg p-4">
          <p class="text-sm text-red-600">{{ error }}</p>
        </div>
      </div>

      <div class="mt-8 text-center text-sm text-gray-500">
        <p>本工具仅用于学习交流，请勿用于商业用途</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import api, { setToken, setRefreshToken, setUser, reconnectSocket } from '../services/api'

const router = useRouter()

const loginType = ref('chaoxing')
const username = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

async function handleLogin() {
  loading.value = true
  error.value = ''

  try {
    const response = await api.post('/auth/login', {
      username: username.value,
      password: password.value,
      type: loginType.value
    })

    if (response.data.success) {
      setToken(response.data.access_token)
      setRefreshToken(response.data.refresh_token)

      // Set user info based on login type
      if (loginType.value === 'admin') {
        setUser(response.data.user)
      } else {
        // For chaoxing login, store account info
        setUser({ ...response.data.account, loginType: 'chaoxing' })
      }

      // Update App.vue user state
      if (window.updateAppUser) {
        window.updateAppUser()
      }

      // Reconnect WebSocket with new token
      reconnectSocket()

      // Redirect based on login type
      if (loginType.value === 'admin') {
        router.push('/admin')
      } else {
        router.push('/dashboard')
      }
    }
  } catch (err) {
    error.value = err.response?.data?.error || '登录失败，请检查用户名和密码'
  } finally {
    loading.value = false
  }
}
</script>

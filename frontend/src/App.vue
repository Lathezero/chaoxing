<template>
  <div id="app" class="min-h-screen bg-gray-50">
    <!-- Navigation -->
    <nav class="bg-white shadow-sm border-b">
      <div class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div class="flex justify-between h-16">
          <div class="flex items-center space-x-8">
            <router-link :to="user?.role === 'admin' ? '/admin' : '/dashboard'" class="text-xl font-bold text-indigo-600">
              超星学习通
            </router-link>
            <div class="flex space-x-4">
              <!-- Chaoxing user navigation -->
              <template v-if="user?.role !== 'admin'">
                <router-link
                  to="/dashboard"
                  class="nav-link"
                  :class="{ 'text-indigo-600': $route.path === '/dashboard' }"
                >
                  仪表盘
                </router-link>
                <router-link
                  to="/courses"
                  class="nav-link"
                  :class="{ 'text-indigo-600': $route.path === '/courses' }"
                >
                  课程
                </router-link>
                <router-link
                  to="/tasks"
                  class="nav-link"
                  :class="{ 'text-indigo-600': $route.path === '/tasks' }"
                >
                  任务
                </router-link>
              </template>
              <!-- Admin user navigation -->
              <template v-if="user?.role === 'admin'">
                <router-link
                  to="/accounts"
                  class="nav-link"
                  :class="{ 'text-indigo-600': $route.path === '/accounts' }"
                >
                  账号管理
                </router-link>
                <router-link
                  to="/admin"
                  class="nav-link"
                  :class="{ 'text-indigo-600': $route.path === '/admin' }"
                >
                  管理员
                </router-link>
                <router-link
                  to="/settings"
                  class="nav-link"
                  :class="{ 'text-indigo-600': $route.path === '/settings' }"
                >
                  设置
                </router-link>
              </template>
            </div>
          </div>
          <div class="flex items-center space-x-4">
            <span class="text-sm text-gray-600">
              {{ user?.username || (user?.loginType === 'chaoxing' ? user?.account_name || user?.username : '用户') }}
              <span v-if="user?.role === 'admin'" class="ml-1 px-2 py-0.5 text-xs bg-purple-100 text-purple-800 rounded">管理员</span>
              <span v-else-if="user?.loginType === 'chaoxing'" class="ml-1 px-2 py-0.5 text-xs bg-green-100 text-green-800 rounded">超星用户</span>
            </span>
            <button
              @click="handleLogout"
              class="px-4 py-2 text-sm text-gray-700 hover:text-gray-900"
            >
              退出
            </button>
          </div>
        </div>
      </div>
    </nav>

    <!-- Main content -->
    <main class="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <router-view />
    </main>

    <!-- Toast notifications -->
    <div
      v-if="toast.show"
      class="fixed bottom-4 right-4 px-6 py-3 rounded-lg shadow-lg z-50 transition-all"
      :class="{
        'bg-green-500 text-white': toast.type === 'success',
        'bg-red-500 text-white': toast.type === 'error',
        'bg-blue-500 text-white': toast.type === 'info'
      }"
    >
      {{ toast.message }}
    </div>
  </div>
</template>

<script setup>
import { onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { isAuthenticated, getUser, clearAuth, closeSocket } from './services/api'

const router = useRouter()
const route = useRoute()

const user = ref(null)

const toast = reactive({
  show: false,
  message: '',
  type: 'info'
})

// Function to update user from localStorage
function updateUser() {
  user.value = getUser()
  console.log('User updated:', user.value)
}

// Watch route changes to update user
watch(() => route.path, () => {
  updateUser()
})

// Also watch for storage events (for updates from other tabs)
window.addEventListener('storage', updateUser)

function showToast(message, type = 'info') {
  toast.message = message
  toast.type = type
  toast.show = true
  setTimeout(() => {
    toast.show = false
  }, 3000)
}

async function handleLogout() {
  try {
    await fetch('/api/auth/logout', { method: 'POST' })
  } catch (e) {
    // Ignore errors
  }

  clearAuth()
  closeSocket()
  user.value = null
  router.push('/login')
}

onMounted(() => {
  updateUser()
})

onUnmounted(() => {
  closeSocket()
  window.removeEventListener('storage', updateUser)
})

// Expose toast globally
window.showToast = showToast

// Expose updateUser function globally so LoginView can call it
window.updateAppUser = updateUser
</script>

<style scoped>
.nav-link {
  @apply px-3 py-2 text-sm font-medium text-gray-700 hover:text-gray-900 rounded-md transition-colors;
}
</style>

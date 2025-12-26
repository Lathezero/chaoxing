<template>
  <div class="space-y-6">
    <div class="flex justify-between items-center">
      <h1 class="text-2xl font-bold text-gray-900">管理员控制台</h1>
    </div>

    <!-- Platform Statistics -->
    <div class="grid grid-cols-1 md:grid-cols-4 gap-4">
      <div class="bg-white rounded-xl shadow-sm p-6">
        <div class="text-sm text-gray-500">总用户数</div>
        <div class="text-2xl font-bold text-gray-900">{{ stats.users?.total || 0 }}</div>
      </div>
      <div class="bg-white rounded-xl shadow-sm p-6">
        <div class="text-sm text-gray-500">超星账号</div>
        <div class="text-2xl font-bold text-gray-900">{{ stats.chaoxing_accounts || 0 }}</div>
      </div>
      <div class="bg-white rounded-xl shadow-sm p-6">
        <div class="text-sm text-gray-500">运行中任务</div>
        <div class="text-2xl font-bold text-green-600">{{ stats.tasks?.running || 0 }}</div>
      </div>
      <div class="bg-white rounded-xl shadow-sm p-6">
        <div class="text-sm text-gray-500">已完成任务</div>
        <div class="text-2xl font-bold text-gray-900">{{ stats.tasks?.completed || 0 }}</div>
      </div>
    </div>

    <!-- User Management -->
    <div class="bg-white rounded-xl shadow-sm p-6">
      <h2 class="text-lg font-semibold text-gray-900 mb-4">用户管理</h2>

      <div v-if="users.length === 0" class="text-center text-gray-500 py-8">
        暂无用户
      </div>

      <div v-else class="overflow-x-auto">
        <table class="min-w-full divide-y divide-gray-200">
          <thead class="bg-gray-50">
            <tr>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">用户</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">角色</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">账号数</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">注册时间</th>
              <th class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">操作</th>
            </tr>
          </thead>
          <tbody class="bg-white divide-y divide-gray-200">
            <tr v-for="user in users" :key="user.id">
              <td class="px-6 py-4 whitespace-nowrap">
                <div class="text-sm font-medium text-gray-900">{{ user.username }}</div>
              </td>
              <td class="px-6 py-4 whitespace-nowrap">
                <span class="px-2 py-1 text-xs rounded" :class="user.role === 'admin' ? 'bg-purple-100 text-purple-800' : 'bg-gray-100 text-gray-800'">
                  {{ user.role === 'admin' ? '管理员' : '用户' }}
                </span>
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                {{ user.chaoxing_accounts_count || 0 }}
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                {{ formatDate(user.created_at) }}
              </td>
              <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                <select
                  v-if="user.id !== currentUser.id"
                  @change="updateUserRole(user.id, $event.target.value)"
                  class="text-sm border border-gray-300 rounded px-2 py-1"
                >
                  <option value="user" :selected="user.role === 'user'">用户</option>
                  <option value="admin" :selected="user.role === 'admin'">管理员</option>
                </select>
                <span v-else class="text-gray-400">当前用户</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Running Tasks -->
    <div class="bg-white rounded-xl shadow-sm p-6">
      <h2 class="text-lg font-semibold text-gray-900 mb-4">运行中的任务</h2>

      <div v-if="runningTasks.length === 0" class="text-center text-gray-500 py-8">
        暂无运行中的任务
      </div>

      <div v-else class="space-y-3">
        <div
          v-for="task in runningTasks"
          :key="task.id"
          class="p-4 border border-gray-200 rounded-lg"
        >
          <div class="flex justify-between items-center">
            <div>
              <div class="font-medium text-gray-900">任务 ID: {{ task.task_id.slice(0, 8) }}</div>
              <div class="text-sm text-gray-500">用户 ID: {{ task.user_id }} | 账号 ID: {{ task.account_id }}</div>
              <div class="text-sm text-gray-500">课程数: {{ task.course_ids?.length || 0 }}</div>
            </div>
            <span class="px-2 py-1 text-xs bg-green-100 text-green-800 rounded">运行中</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api, { getUser } from '../services/api'

const stats = ref({})
const users = ref([])
const runningTasks = ref([])
const currentUser = ref(getUser() || {})

async function loadStats() {
  try {
    const response = await api.get('/admin/stats')
    if (response.data.success) {
      stats.value = response.data.stats
      runningTasks.value = response.data.running_tasks || []
    }
  } catch (error) {
    console.error('Failed to load stats:', error)
  }
}

async function loadUsers() {
  try {
    const response = await api.get('/admin/users')
    if (response.data.success) {
      users.value = response.data.users
    }
  } catch (error) {
    console.error('Failed to load users:', error)
  }
}

async function updateUserRole(userId, newRole) {
  try {
    const response = await api.put(`/admin/users/${userId}/role`, { role: newRole })
    if (response.data.success) {
      await loadUsers()
    }
  } catch (error) {
    alert(error.response?.data?.error || '更新角色失败')
  }
}

function formatDate(dateString) {
  if (!dateString) return '-'
  return new Date(dateString).toLocaleString('zh-CN')
}

onMounted(() => {
  loadStats()
  loadUsers()
})
</script>

<template>
  <div class="space-y-6">
    <div class="flex justify-between items-center">
      <h1 class="text-2xl font-bold text-gray-900">超星账号管理</h1>
    </div>

    <!-- Add account form -->
    <div class="bg-white rounded-xl shadow-sm p-6">
      <h2 class="text-lg font-semibold text-gray-900 mb-4">添加账号</h2>
      <p class="text-sm text-gray-600 mb-4">
        添加账号时只需要填写显示名字和超星用户名。用户首次登录时会自动保存密码。
      </p>

      <form @submit.prevent="addAccount" class="space-y-4">
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">显示名字</label>
            <input
              v-model="newAccount.name"
              type="text"
              required
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              placeholder="例如：张三"
            />
            <p class="mt-1 text-xs text-gray-500">用于区分不同用户</p>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">超星用户名</label>
            <input
              v-model="newAccount.username"
              type="text"
              required
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              placeholder="手机号或邮箱"
            />
            <p class="mt-1 text-xs text-gray-500">用于登录超星学习通</p>
          </div>
        </div>

        <button
          type="submit"
          :disabled="adding"
          class="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
        >
          {{ adding ? '添加中...' : '添加账号' }}
        </button>
      </form>
    </div>

    <!-- Accounts list -->
    <div class="bg-white rounded-xl shadow-sm p-6">
      <h2 class="text-lg font-semibold text-gray-900 mb-4">账号列表</h2>

      <div v-if="accounts.length === 0" class="text-center text-gray-500 py-8">
        还没有添加任何账号
      </div>

      <div v-else class="space-y-3">
        <div
          v-for="account in accounts"
          :key="account.id"
          class="flex items-center justify-between p-4 border border-gray-200 rounded-lg hover:bg-gray-50"
        >
          <div class="flex items-center space-x-4">
            <div class="flex-1">
              <h3 class="font-medium text-gray-900">
                {{ account.account_name }}
                <span v-if="account.is_active" class="ml-2 px-2 py-1 text-xs bg-indigo-100 text-indigo-800 rounded">默认</span>
              </h3>
              <p class="text-sm text-gray-500">超星用户名: {{ account.username }}</p>
            </div>
            <div class="flex items-center space-x-2">
              <button
                @click="checkAccountStatus(account)"
                class="px-3 py-1 text-sm bg-blue-100 text-blue-700 rounded hover:bg-blue-200"
              >
                检查状态
              </button>
              <button
                @click="deleteAccount(account.id)"
                class="px-3 py-1 text-sm bg-red-100 text-red-700 rounded hover:bg-red-200"
              >
                删除
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Status message -->
    <div v-if="message" class="rounded-md p-4" :class="messageType === 'error' ? 'bg-red-50' : 'bg-green-50'">
      <p class="text-sm" :class="messageType === 'error' ? 'text-red-800' : 'text-green-800'">{{ message }}</p>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../services/api'

const accounts = ref([])
const adding = ref(false)
const message = ref('')
const messageType = ref('success')

const newAccount = ref({
  name: '',
  username: ''
})

async function loadAccounts() {
  try {
    const response = await api.get('/accounts')
    if (response.data.success) {
      accounts.value = response.data.accounts
    }
  } catch (error) {
    console.error('Failed to load accounts:', error)
    showMessage('加载账号列表失败', 'error')
  }
}

async function addAccount() {
  adding.value = true
  message.value = ''

  try {
    const response = await api.post('/accounts', {
      account_name: newAccount.value.name,
      username: newAccount.value.username
    })

    if (response.data.success) {
      showMessage('账号添加成功', 'success')
      newAccount.value = { name: '', username: '' }
      await loadAccounts()
    }
  } catch (error) {
    showMessage(error.response?.data?.error || '添加账号失败', 'error')
  } finally {
    adding.value = false
  }
}

async function checkAccountStatus(account) {
  try {
    const response = await api.get(`/accounts/${account.id}/status`)
    if (response.data.success) {
      if (response.data.logged_in) {
        showMessage(`账号 ${account.account_name} 登录状态正常`, 'success')
      } else {
        showMessage(`账号 ${account.account_name}: ${response.data.message}`, 'error')
      }
    }
  } catch (error) {
    showMessage(error.response?.data?.error || '检查状态失败', 'error')
  }
}

async function deleteAccount(accountId) {
  if (!confirm('确定要删除这个账号吗？')) return

  try {
    const response = await api.delete(`/accounts/${accountId}`)
    if (response.data.success) {
      showMessage('账号删除成功', 'success')
      await loadAccounts()
    }
  } catch (error) {
    showMessage(error.response?.data?.error || '删除账号失败', 'error')
  }
}

function showMessage(text, type = 'success') {
  message.value = text
  messageType.value = type
  setTimeout(() => {
    message.value = ''
  }, 5000)
}

onMounted(() => {
  loadAccounts()
})
</script>

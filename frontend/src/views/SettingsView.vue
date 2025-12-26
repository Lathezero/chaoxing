<template>
  <div class="space-y-6">
    <div class="flex justify-between items-center">
      <h1 class="text-2xl font-bold text-gray-900">设置</h1>
    </div>

    <!-- Question Database Settings -->
    <div class="bg-white rounded-xl shadow-sm p-6">
      <h2 class="text-lg font-semibold text-gray-900 mb-4">题库设置</h2>

      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-2">题库提供商</label>
          <select
            v-model="config.tiku.provider"
            class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
          >
            <option value="">不使用题库</option>
            <option v-for="(provider, key) in tikuProviders" :key="key" :value="key">
              {{ provider.name }} - {{ provider.description }}
            </option>
          </select>
        </div>

        <!-- Common tiku settings -->
        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">提交答题</label>
            <select
              v-model="config.tiku.submit"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            >
              <option :value="false">否（仅保存答案）</option>
              <option :value="true">是（达到覆盖率后提交）</option>
            </select>
            <p class="text-xs text-gray-500 mt-1">开启后会在达到题库覆盖率时自动提交，正确率不做保证</p>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">最低覆盖率</label>
            <input
              v-model.number="config.tiku.cover_rate"
              type="number"
              step="0.1"
              min="0"
              max="1"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            />
            <p class="text-xs text-gray-500 mt-1">搜到的题目占总题目的比例，0-1之间</p>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">查询间隔（秒）</label>
            <input
              v-model.number="config.tiku.delay"
              type="number"
              step="0.1"
              min="0"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            />
          </div>
        </div>

        <!-- Provider-specific settings -->
        <div v-if="config.tiku.provider === 'TikuYanxi' || config.tiku.provider === 'TikuLike'" class="border-t pt-4">
          <label class="block text-sm font-medium text-gray-700 mb-2">Token（多个用英文逗号分隔）</label>
          <textarea
            v-model="config.tiku.tokens"
            rows="3"
            class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            placeholder="请输入Token"
          ></textarea>
        </div>

        <!-- LIKE API specific settings -->
        <div v-if="config.tiku.provider === 'TikuLike'" class="border-t pt-4 space-y-4">
          <h3 class="text-sm font-medium text-gray-900">LIKE知识库专属设置</h3>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label class="flex items-center">
                <input
                  type="checkbox"
                  v-model="config.tiku.likeapi_search"
                  class="w-4 h-4 text-indigo-600 border-gray-300 rounded focus:ring-indigo-500"
                />
                <span class="ml-2 text-sm text-gray-700">启用联网搜索</span>
              </label>
            </div>
            <div>
              <label class="flex items-center">
                <input
                  type="checkbox"
                  v-model="config.tiku.likeapi_vision"
                  class="w-4 h-4 text-indigo-600 border-gray-300 rounded focus:ring-indigo-500"
                />
                <span class="ml-2 text-sm text-gray-700">启用视觉能力</span>
              </label>
            </div>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">模型</label>
            <input
              v-model="config.tiku.likeapi_model"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              placeholder="glm-4.5-air"
            />
          </div>
        </div>

        <!-- AI specific settings -->
        <div v-if="config.tiku.provider === 'AI'" class="border-t pt-4 space-y-4">
          <h3 class="text-sm font-medium text-gray-900">AI大模型设置</h3>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">API Endpoint</label>
            <input
              v-model="config.tiku.endpoint"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              placeholder="https://api.example.com/v1"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">API Key</label>
            <input
              v-model="config.tiku.key"
              type="password"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              placeholder="sk-..."
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">模型</label>
            <input
              v-model="config.tiku.model"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              placeholder="gpt-3.5-turbo"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">请求间隔（秒）</label>
            <input
              v-model.number="config.tiku.min_interval_seconds"
              type="number"
              min="0"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            />
          </div>
        </div>

        <!-- SiliconFlow specific settings -->
        <div v-if="config.tiku.provider === 'SiliconFlow'" class="border-t pt-4 space-y-4">
          <h3 class="text-sm font-medium text-gray-900">硅基流动AI设置</h3>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">API Key</label>
            <input
              v-model="config.tiku.siliconflow_key"
              type="password"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              placeholder="请输入硅基流动API Key"
            />
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">模型</label>
            <input
              v-model="config.tiku.siliconflow_model"
              type="text"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
              placeholder="deepseek-ai/DeepSeek-R1"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- Notification Settings -->
    <div class="bg-white rounded-xl shadow-sm p-6">
      <h2 class="text-lg font-semibold text-gray-900 mb-4">通知设置</h2>

      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-2">通知服务</label>
          <select
            v-model="config.notification.provider"
            class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
          >
            <option value="">不使用通知</option>
            <option v-for="(provider, key) in notificationProviders" :key="key" :value="key">
              {{ provider.name }} - {{ provider.description }}
            </option>
          </select>
        </div>

        <div v-if="config.notification.provider" class="border-t pt-4">
          <label class="block text-sm font-medium text-gray-700 mb-2">通知URL</label>
          <input
            v-model="config.notification.url"
            type="text"
            class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            placeholder="请输入通知服务的URL"
          />
          <p class="text-xs text-gray-500 mt-1">
            根据选择的服务填写对应的URL格式
          </p>
        </div>

        <div v-if="config.notification.provider === 'Telegram'" class="border-t pt-4">
          <label class="block text-sm font-medium text-gray-700 mb-2">Chat ID</label>
          <input
            v-model="config.notification.tg_chat_id"
            type="text"
            class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            placeholder="请输入Telegram Chat ID"
          />
        </div>
      </div>
    </div>

    <!-- Save button -->
    <div class="flex justify-end">
      <button
        @click="saveConfig"
        :disabled="saving"
        class="px-6 py-3 bg-indigo-600 text-white rounded-lg font-medium hover:bg-indigo-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
      >
        {{ saving ? '保存中...' : '保存设置' }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import api from '../services/api'

const config = ref({
  speed: 1.0,
  jobs: 4,
  notopen_action: 'retry',
  tiku: {
    provider: '',
    submit: false,
    cover_rate: 0.9,
    delay: 1.0,
    tokens: '',
    likeapi_search: false,
    likeapi_vision: true,
    likeapi_model: 'glm-4.5-air',
    likeapi_retry: true,
    likeapi_retry_times: 3,
    endpoint: '',
    key: '',
    model: '',
    min_interval_seconds: 3,
    siliconflow_key: '',
    siliconflow_model: 'deepseek-ai/DeepSeek-R1',
    siliconflow_endpoint: 'https://api.siliconflow.cn/v1/chat/completions'
  },
  notification: {
    provider: '',
    url: '',
    tg_chat_id: ''
  }
})

const tikuProviders = ref({})
const notificationProviders = ref({})
const saving = ref(false)

async function loadProviders() {
  try {
    const [tikuRes, notificationRes] = await Promise.all([
      api.get('/config/tiku/providers'),
      api.get('/config/notification/providers')
    ])

    if (tikuRes.data.success) {
      tikuProviders.value = tikuRes.data.providers
    }
    if (notificationRes.data.success) {
      notificationProviders.value = notificationRes.data.providers
    }
  } catch (error) {
    console.error('Failed to load providers:', error)
  }
}

async function loadConfig() {
  try {
    const response = await api.get('/config')
    if (response.data.success) {
      // Deep merge for nested objects
      const serverConfig = response.data.config

      // Merge top-level properties (only if not null/undefined)
      if (serverConfig.speed != null) config.value.speed = serverConfig.speed
      if (serverConfig.jobs != null) config.value.jobs = serverConfig.jobs
      if (serverConfig.notopen_action != null) config.value.notopen_action = serverConfig.notopen_action

      // Merge tiku config
      if (serverConfig.tiku) {
        for (const key in serverConfig.tiku) {
          if (serverConfig.tiku[key] !== null && serverConfig.tiku[key] !== undefined) {
            config.value.tiku[key] = serverConfig.tiku[key]
          }
        }
      }

      // Merge notification config
      if (serverConfig.notification) {
        for (const key in serverConfig.notification) {
          if (serverConfig.notification[key] !== null && serverConfig.notification[key] !== undefined) {
            config.value.notification[key] = serverConfig.notification[key]
          }
        }
      }

      console.log('Loaded config from:', response.data.source)
    }
  } catch (error) {
    console.error('Failed to load config:', error)
  }
}

async function saveConfig() {
  saving.value = true

  try {
    const response = await api.put('/config', config.value)
    if (response.data.success) {
      window.showToast('设置已保存', 'success')
    } else {
      window.showToast('保存失败: ' + (response.data.error || '未知错误'), 'error')
    }
  } catch (error) {
    window.showToast('保存失败: ' + (error.response?.data?.error || error.message), 'error')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadProviders()
  loadConfig()
})
</script>

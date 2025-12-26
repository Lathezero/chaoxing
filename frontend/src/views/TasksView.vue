<template>
  <div class="space-y-6">
    <div class="flex justify-between items-center">
      <h1 class="text-2xl font-bold text-gray-900">学习任务</h1>
    </div>

    <!-- Task status card -->
    <div class="bg-white rounded-xl shadow-sm p-6">
      <div class="flex items-center justify-between mb-6">
        <div>
          <h2 class="text-lg font-semibold text-gray-900">任务状态</h2>
          <p class="text-sm text-gray-500">当前状态: {{ taskStatusText }}</p>
        </div>
        <div class="flex items-center space-x-3">
          <button
            v-if="taskStatus.state === 'running'"
            @click="pauseTask"
            class="px-4 py-2 bg-yellow-500 text-white rounded-lg hover:bg-yellow-600 transition-colors"
          >
            暂停
          </button>
          <button
            v-if="taskStatus.state === 'paused'"
            @click="resumeTask"
            class="px-4 py-2 bg-green-500 text-white rounded-lg hover:bg-green-600 transition-colors"
          >
            继续
          </button>
          <button
            v-if="['running', 'paused'].includes(taskStatus.state)"
            @click="stopTask"
            class="px-4 py-2 bg-red-500 text-white rounded-lg hover:bg-red-600 transition-colors"
          >
            停止
          </button>
        </div>
      </div>

      <!-- Progress bar -->
      <div v-if="taskStatus.state === 'running' || taskStatus.state === 'paused'" class="space-y-2">
        <div class="flex justify-between text-sm">
          <span class="text-gray-600">进度</span>
          <span class="font-medium">{{ progress.current }} / {{ progress.total }}</span>
        </div>
        <div class="w-full bg-gray-200 rounded-full h-3">
          <div
            class="bg-indigo-600 h-3 rounded-full transition-all duration-300"
            :style="{ width: progressPercentage + '%' }"
          ></div>
        </div>
        <p class="text-sm text-gray-600">{{ progress.statusText }}</p>
      </div>
    </div>

    <!-- Start new task -->
    <div v-if="taskStatus.state === 'idle' || taskStatus.state === 'completed'" class="bg-white rounded-xl shadow-sm p-6">
      <h2 class="text-lg font-semibold text-gray-900 mb-4">开始新任务</h2>

      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-2">选择课程</label>
          <div v-if="availableCourses.length === 0" class="text-sm text-gray-500">
            请先到
            <router-link to="/courses" class="text-indigo-600 hover:underline">课程页面</router-link>
            选择课程
          </div>
          <div v-else class="grid grid-cols-1 md:grid-cols-2 gap-3">
            <label
              v-for="course in availableCourses"
              :key="course.courseId"
              class="flex items-center p-3 border border-gray-200 rounded-lg cursor-pointer hover:bg-gray-50"
            >
              <input
                type="checkbox"
                :value="course.courseId"
                v-model="selectedCourseIds"
                class="w-4 h-4 text-indigo-600 border-gray-300 rounded focus:ring-indigo-500"
              />
              <span class="ml-3 text-sm font-medium text-gray-900">{{ course.title }}</span>
            </label>
          </div>
        </div>

        <!-- Task settings -->
        <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">播放倍速</label>
            <select
              v-model.number="taskConfig.speed"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            >
              <option :value="1">1x</option>
              <option :value="1.25">1.25x</option>
              <option :value="1.5">1.5x</option>
              <option :value="1.75">1.75x</option>
              <option :value="2">2x</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">并发任务数</label>
            <select
              v-model.number="taskConfig.jobs"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            >
              <option :value="1">1</option>
              <option :value="2">2</option>
              <option :value="4">4</option>
              <option :value="6">6</option>
              <option :value="8">8</option>
            </select>
          </div>
          <div>
            <label class="block text-sm font-medium text-gray-700 mb-2">遇到关闭任务</label>
            <select
              v-model="taskConfig.notopen_action"
              class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
            >
              <option value="retry">重试</option>
              <option value="ask">询问</option>
              <option value="continue">继续</option>
            </select>
          </div>
        </div>

        <button
          @click="startTasks"
          :disabled="selectedCourseIds.length === 0 || starting"
          class="w-full py-3 bg-indigo-600 text-white rounded-lg font-medium hover:bg-indigo-700 disabled:bg-gray-400 disabled:cursor-not-allowed transition-colors"
        >
          {{ starting ? '启动中...' : '开始学习' }}
        </button>
      </div>
    </div>

    <!-- Progress log -->
    <div class="bg-white rounded-xl shadow-sm p-6">
      <h2 class="text-lg font-semibold text-gray-900 mb-4">执行日志</h2>
      <div class="bg-gray-900 rounded-lg p-4 h-96 overflow-y-auto font-mono text-sm">
        <div v-for="(log, index) in progressLogs" :key="index" class="mb-1">
          <span class="text-gray-400">[{{ log.time }}]</span>
          <span :class="{
            'text-green-400': log.type === 'success',
            'text-red-400': log.type === 'error',
            'text-yellow-400': log.type === 'warning',
            'text-blue-400': log.type === 'info',
            'text-gray-300': log.type === 'default'
          }">
            {{ log.message }}
          </span>
        </div>
        <div v-if="progressLogs.length === 0" class="text-gray-500">等待任务开始...</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import api from '../services/api'
import { getSocket } from '../services/api'

const taskStatus = ref({ state: 'idle' })
const selectedCourseIds = ref([])
const availableCourses = ref([])
const starting = ref(false)

const taskConfig = ref({
  speed: 1.0,
  jobs: 4,
  notopen_action: 'retry'
})

const progress = ref({
  current: 0,
  total: 0,
  statusText: ''
})

const progressLogs = ref([])

const taskStatusText = computed(() => {
  const statusMap = {
    idle: '空闲',
    running: '运行中',
    paused: '已暂停',
    stopped: '已停止',
    completed: '已完成',
    error: '错误'
  }
  return statusMap[taskStatus.value.state] || '未知'
})

const progressPercentage = computed(() => {
  if (progress.value.total === 0) return 0
  return Math.round((progress.value.current / progress.value.total) * 100)
})

function addLog(message, type = 'default') {
  const time = new Date().toLocaleTimeString()
  progressLogs.value.push({ time, message, type })
  // Keep only last 500 logs
  if (progressLogs.value.length > 500) {
    progressLogs.value.shift()
  }
}

async function loadTaskStatus() {
  try {
    const response = await api.get('/tasks/status')
    if (response.data.success) {
      taskStatus.value = response.data.status
    }
  } catch (error) {
    console.error('Failed to load task status:', error)
  }
}

async function loadAvailableCourses() {
  try {
    const response = await api.get('/courses')
    if (response.data.success) {
      availableCourses.value = response.data.courses || []
    }
  } catch (error) {
    console.error('Failed to load courses:', error)
  }

  // Check if there are pre-selected courses
  const preSelected = sessionStorage.getItem('selectedCourses')
  if (preSelected) {
    selectedCourseIds.value = JSON.parse(preSelected)
    sessionStorage.removeItem('selectedCourses')
  }
}

async function startTasks() {
  if (selectedCourseIds.value.length === 0) return

  starting.value = true
  addLog(`开始学习 ${selectedCourseIds.value.length} 个课程...`, 'info')

  try {
    // Get full config from server (including tiku settings)
    const configRes = await api.get('/config')
    const fullConfig = configRes.data.config

    // Merge with task config (task settings override)
    const finalConfig = {
      ...fullConfig,
      speed: taskConfig.value.speed,
      jobs: taskConfig.value.jobs,
      notopen_action: taskConfig.value.notopen_action
    }

    const response = await api.post('/tasks/start', {
      course_ids: selectedCourseIds.value,
      config: finalConfig
    })

    if (response.data.success) {
      addLog(response.data.message, 'success')
      await loadTaskStatus()
    } else {
      addLog(response.data.error || '启动失败', 'error')
    }
  } catch (error) {
    addLog('启动失败: ' + (error.response?.data?.error || error.message), 'error')
  } finally {
    starting.value = false
  }
}

async function pauseTask() {
  try {
    const response = await api.post('/tasks/pause')
    if (response.data.success) {
      addLog('任务已暂停', 'warning')
      await loadTaskStatus()
    }
  } catch (error) {
    addLog('暂停失败', 'error')
  }
}

async function resumeTask() {
  try {
    const response = await api.post('/tasks/resume')
    if (response.data.success) {
      addLog('任务已恢复', 'success')
      await loadTaskStatus()
    }
  } catch (error) {
    addLog('恢复失败', 'error')
  }
}

async function stopTask() {
  if (!confirm('确定要停止任务吗？')) return

  try {
    const response = await api.post('/tasks/stop')
    if (response.data.success) {
      addLog('任务已停止', 'warning')
      await loadTaskStatus()
    }
  } catch (error) {
    addLog('停止失败', 'error')
  }
}

function handleProgressUpdate(data) {
  switch (data.type) {
    case 'task_started':
      addLog('任务已开始', 'success')
      loadTaskStatus()
      break
    case 'task_completed':
      addLog('所有课程学习任务已完成', 'success')
      loadTaskStatus()
      break
    case 'task_stopped':
      addLog('任务已停止', 'warning')
      loadTaskStatus()
      break
    case 'task_paused':
      addLog('任务已暂停', 'warning')
      loadTaskStatus()
      break
    case 'task_resumed':
      addLog('任务已恢复', 'success')
      loadTaskStatus()
      break
    case 'task_error':
      addLog(`错误: ${data.data.error}`, 'error')
      loadTaskStatus()
      break
    case 'course_started':
      addLog(`开始学习课程: ${data.data.course_name}`, 'info')
      break
    case 'course_progress':
      progress.value.total = data.data.total_chapters
      addLog(`课程进度: ${data.data.total_chapters} 个章节`, 'info')
      break
    case 'chapter_completed':
      progress.value.current = data.data.chapter_index + 1
      const resultText = {
        'SUCCESS': '完成',
        'ERROR': '错误',
        'NOT_OPEN': '未开放',
        'PENDING': '待处理'
      }
      addLog(`章节: ${data.data.title} - ${resultText[data.data.result] || data.data.result}`,
        data.data.result === 'SUCCESS' ? 'success' : data.data.result === 'ERROR' ? 'error' : 'info')
      break
    case 'course_error':
      addLog(`课程错误: ${data.data.error}`, 'error')
      break
  }
}

onMounted(async () => {
  await loadTaskStatus()
  await loadAvailableCourses()

  // Subscribe to progress updates
  try {
    const socket = getSocket()
    if (socket) {
      socket.on('progress', handleProgressUpdate)
    }
  } catch (error) {
    console.error('Failed to connect to WebSocket:', error)
    // WebSocket connection failed, but page should still work
  }
})

onUnmounted(() => {
  try {
    const socket = getSocket()
    if (socket) {
      socket.off('progress', handleProgressUpdate)
    }
  } catch (error) {
    console.error('Error cleaning up WebSocket:', error)
  }
})
</script>

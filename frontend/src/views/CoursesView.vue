<template>
  <div class="space-y-6">
    <div class="flex justify-between items-center">
      <h1 class="text-2xl font-bold text-gray-900">课程列表</h1>
      <button
        @click="loadCourses"
        class="px-4 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition-colors"
      >
        刷新
      </button>
    </div>

    <!-- Loading state -->
    <div v-if="loading" class="flex justify-center py-12">
      <div class="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600"></div>
    </div>

    <!-- Error state -->
    <div v-else-if="error" class="bg-red-50 border border-red-200 rounded-lg p-6">
      <p class="text-red-600">{{ error }}</p>
    </div>

    <!-- Course list -->
    <div v-else class="space-y-4">
      <div v-for="course in courses" :key="course.courseId" class="bg-white rounded-xl shadow-sm p-6">
        <div class="flex items-start justify-between">
          <div class="flex-1">
            <h3 class="text-lg font-semibold text-gray-900">{{ course.title }}</h3>
            <p class="text-sm text-gray-500 mt-1">课程ID: {{ course.courseId }}</p>
            <div class="mt-3 flex items-center space-x-4 text-sm">
              <span class="px-3 py-1 bg-blue-100 text-blue-700 rounded-full">
                {{ course.courseType === 1 ? '必修课' : '选修课' }}
              </span>
              <span class="text-gray-600">
                {{ course.teacher || '-' }}
              </span>
            </div>
          </div>
          <div class="flex items-center space-x-3">
            <button
              @click="viewCourseDetails(course)"
              class="px-4 py-2 text-sm font-medium text-indigo-600 hover:bg-indigo-50 rounded-lg transition-colors"
            >
              查看详情
            </button>
            <label class="flex items-center">
              <input
                type="checkbox"
                :value="course.courseId"
                v-model="selectedCourses"
                class="w-4 h-4 text-indigo-600 border-gray-300 rounded focus:ring-indigo-500"
              />
              <span class="ml-2 text-sm text-gray-600">选择</span>
            </label>
          </div>
        </div>

        <!-- Course details (expanded) -->
        <div v-if="expandedCourse === course.courseId" class="mt-6 pt-6 border-t border-gray-200">
          <div v-if="loadingPoints" class="flex justify-center py-4">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-indigo-600"></div>
          </div>
          <div v-else class="space-y-2">
            <div
              v-for="(point, index) in coursePoints"
              :key="index"
              class="flex items-center justify-between p-3 rounded-lg"
              :class="point.has_finished ? 'bg-green-50' : 'bg-gray-50'"
            >
              <div class="flex items-center space-x-3">
                <span class="text-sm text-gray-500 w-8">{{ index + 1 }}</span>
                <span class="text-sm font-medium text-gray-900">{{ point.title }}</span>
              </div>
              <span
                class="px-2 py-1 text-xs rounded"
                :class="point.has_finished ? 'bg-green-100 text-green-700' : 'bg-gray-200 text-gray-700'"
              >
                {{ point.has_finished ? '已完成' : '未完成' }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- No courses -->
      <div v-if="courses.length === 0" class="text-center py-12 text-gray-500">
        暂无课程
      </div>
    </div>

    <!-- Action buttons -->
    <div v-if="selectedCourses.length > 0" class="fixed bottom-6 left-1/2 transform -translate-x-1/2">
      <div class="bg-white rounded-xl shadow-lg p-4 flex items-center space-x-4">
        <span class="text-sm text-gray-600">已选择 {{ selectedCourses.length }} 个课程</span>
        <router-link
          to="/tasks"
          class="px-6 py-2 bg-indigo-600 text-white rounded-lg hover:bg-indigo-700 transition-colors"
          @click="passSelectedCourses"
        >
          开始学习
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '../services/api'

const router = useRouter()
const courses = ref([])
const selectedCourses = ref([])
const loading = ref(false)
const loadingPoints = ref(false)
const error = ref('')
const expandedCourse = ref(null)
const coursePoints = ref([])

async function loadCourses() {
  loading.value = true
  error.value = ''

  try {
    const response = await api.get('/courses')
    if (response.data.success) {
      courses.value = response.data.courses || []
    } else {
      error.value = response.data.error || '加载课程失败'
    }
  } catch (err) {
    console.error('Failed to load courses:', err)
    if (err.response?.status === 401) {
      error.value = '未登录或登录已过期，请重新登录'
    } else {
      error.value = '加载课程失败: ' + (err.response?.data?.error || err.message || '未知错误')
    }
  } finally {
    loading.value = false
  }
}

async function viewCourseDetails(course) {
  if (expandedCourse.value === course.courseId) {
    expandedCourse.value = null
    return
  }

  expandedCourse.value = course.courseId
  loadingPoints.value = true

  try {
    const response = await api.get(`/courses/${course.courseId}/points`)
    if (response.data.success) {
      coursePoints.value = response.data.points?.points || []
    } else {
      console.error('Failed to load course points:', response.data.error)
      window.showToast(response.data.error || '加载章节失败', 'error')
      coursePoints.value = []
    }
  } catch (err) {
    console.error('Failed to load course points:', err)
    window.showToast('加载章节失败: ' + (err.response?.data?.error || err.message || '未知错误'), 'error')
    coursePoints.value = []
  } finally {
    loadingPoints.value = false
  }
}

function passSelectedCourses() {
  sessionStorage.setItem('selectedCourses', JSON.stringify(selectedCourses.value))
}

onMounted(() => {
  loadCourses()
})
</script>

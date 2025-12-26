import { createRouter, createWebHistory } from 'vue-router'
import { isAuthenticated, getUser } from './services/api'

const routes = [
  {
    path: '/',
    redirect: '/dashboard'
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('./views/LoginView.vue'),
    meta: { guest: true }
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('./views/DashboardView.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/courses',
    name: 'Courses',
    component: () => import('./views/CoursesView.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/tasks',
    name: 'Tasks',
    component: () => import('./views/TasksView.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/accounts',
    name: 'Accounts',
    component: () => import('./views/AccountsView.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/settings',
    name: 'Settings',
    component: () => import('./views/SettingsView.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  },
  {
    path: '/admin',
    name: 'Admin',
    component: () => import('./views/AdminView.vue'),
    meta: { requiresAuth: true, requiresAdmin: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// Navigation guard for authentication
router.beforeEach((to, from, next) => {
  const loggedIn = isAuthenticated()
  const user = getUser()
  const isAdmin = user?.role === 'admin'

  // Routes that should only be accessible by Chaoxing users (not admins)
  const chaoxingOnlyRoutes = ['/dashboard', '/courses', '/tasks']
  const isChaoxingOnlyRoute = chaoxingOnlyRoutes.some(route => to.path.startsWith(route))

  if (to.meta.requiresAuth && !loggedIn) {
    // Redirect to login if not authenticated
    next('/login')
  } else if (to.meta.requiresAdmin && !isAdmin) {
    // Redirect to dashboard if not admin
    next('/dashboard')
  } else if (isAdmin && isChaoxingOnlyRoute) {
    // Admin users should not access Chaoxing user routes
    next('/admin')
  } else if (to.meta.guest && loggedIn) {
    // Redirect to dashboard if already logged in
    next(isAdmin ? '/admin' : '/dashboard')
  } else {
    next()
  }
})

export default router

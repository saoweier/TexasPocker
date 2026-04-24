import { createRouter, createWebHistory, NavigationGuardNext, RouteLocationNormalized } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

// Routes that require authentication
const protectedRoutes = ['/lobby', '/rooms', '/games', '/stats', '/profile']

// Routes that should redirect to lobby if already logged in
const authRoutes = ['/login', '/register']

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/lobby' },
    { path: '/login', name: 'login', component: () => import('@/views/auth/LoginView.vue'), meta: { layout: 'auth' } },
    { path: '/register', name: 'register', component: () => import('@/views/auth/RegisterView.vue'), meta: { layout: 'auth' } },
    { path: '/lobby', name: 'lobby', component: () => import('@/views/lobby/LobbyView.vue'), meta: { layout: 'main' } },
    { path: '/profile', name: 'profile', component: () => import('@/views/profile/ProfileView.vue'), meta: { layout: 'main' } },
    { path: '/stats', name: 'stats', component: () => import('@/views/stats/StatsView.vue'), meta: { layout: 'main' } },
    { path: '/rooms/:roomId(\\d+)', name: 'room', component: () => import('@/views/room/RoomView.vue'), meta: { layout: 'main' } },
    { path: '/games/:gameId(\\d+)', name: 'game', component: () => import('@/views/game/GameView.vue'), meta: { layout: 'main' } },
  ]
})

// Navigation guard
router.beforeEach(async (to: RouteLocationNormalized, from: RouteLocationNormalized, next: NavigationGuardNext) => {
  const authStore = useAuthStore()
  const localToken = localStorage.getItem('access_token')

  if (!authStore.token && localToken) {
    authStore.token = localToken
  }
  
  // Check if we have a token but no user data - fetch user data
  if (authStore.token && !authStore.user) {
    try {
      await authStore.fetchMe()
    } catch {
      // Token invalid - clear it
      authStore.logout()
    }
  }
  
  const isProtected = protectedRoutes.some(route => to.path.startsWith(route))
  const isAuthRoute = authRoutes.includes(to.path)
  
  if (isProtected && !authStore.isLoggedIn) {
    next({ name: 'login', query: { redirect: to.fullPath } })
  } else if (isProtected && authStore.isLoggedIn && !authStore.user) {
    next({ name: 'login', query: { redirect: to.fullPath } })
  } else if (isAuthRoute && authStore.isLoggedIn) {
    // Already logged in, redirect to lobby
    next({ name: 'lobby' })
  } else {
    next()
  }
})

export default router

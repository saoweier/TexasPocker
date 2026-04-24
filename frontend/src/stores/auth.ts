import { defineStore } from 'pinia'
import request from '@/api/request'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('access_token') || '',
    user: null as any
  }),
  
  getters: {
    isLoggedIn: (state) => !!state.token
  },
  
  actions: {
    async login(email: string, password: string) {
      const res = await request.post('/auth/login', { email, password })
      this.token = res.access_token
      localStorage.setItem('access_token', this.token)
      await this.fetchMe()
    },
    
    async fetchMe() {
      try {
        this.user = await request.get('/users/me')
        return this.user
      } catch (error) {
        this.user = null
        throw error
      }
    },
    
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('access_token')
    }
  }
})

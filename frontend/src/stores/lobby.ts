import { defineStore } from 'pinia'
import request from '@/api/request'

export const useLobbyStore = defineStore('lobby', {
  state: () => ({
    rooms: [] as any[],
    loading: false
  }),
  
  actions: {
    async fetchRooms() {
      this.loading = true
      try {
        this.rooms = await request.get('/rooms')
      } finally {
        this.loading = false
      }
    },
    
    async createRoom(data: any) {
      return await request.post('/rooms', data)
    },

    async forceCloseRoom(roomId: number) {
      await request.post(`/rooms/${roomId}/force-close`)
      this.rooms = this.rooms.filter((room) => room.id !== roomId)
    }
  }
})

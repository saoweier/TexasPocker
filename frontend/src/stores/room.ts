import { defineStore } from 'pinia'
import request from '@/api/request'

export const useRoomStore = defineStore('room', {
  state: () => ({
    currentRoom: null as any,
    players: [] as any[]
  }),
  
  actions: {
    assertValidRoomId(roomId: number) {
      if (!Number.isInteger(roomId) || roomId <= 0) {
        throw new Error('Invalid room id')
      }
    },

    applyRoomSnapshot(snapshot: any) {
      this.currentRoom = snapshot
      this.players = snapshot?.players || []
    },

    async fetchRoom(roomId: number) {
      this.assertValidRoomId(roomId)
      const res = await request.get(`/rooms/${roomId}`)
      this.applyRoomSnapshot(res)
      return res
    },
    
    async createRoom(data: any) {
      const room = await request.post('/rooms', data)
      await this.fetchRoom(room.id)
      return room
    },
    
    async joinRoom(roomCode: string, password?: string) {
      const joined = await request.post('/rooms/join', { room_code: roomCode, password })
      return await this.fetchRoom(joined.room_id)
    },

    async joinRoomById(roomId: number, password?: string) {
      this.assertValidRoomId(roomId)
      const joined = await request.post(`/rooms/${roomId}/join`, { password })
      const room = await this.fetchRoom(joined.room_id)
      return { ...room, join_status: joined.join_status }
    },
    
    async leaveRoom(roomId: number, dissolve = false) {
      this.assertValidRoomId(roomId)
      await request.post(`/rooms/${roomId}/leave`, { dissolve })
      this.currentRoom = null
      this.players = []
    },
    
    async toggleReady(roomId: number) {
      this.assertValidRoomId(roomId)
      const result = await request.post(`/rooms/${roomId}/ready`)
      await this.fetchRoom(roomId)
      return result
    },
    
    async addAI(roomId: number, aiCharacterId: number) {
      this.assertValidRoomId(roomId)
      return await request.post(`/rooms/${roomId}/add-ai`, { ai_character_id: aiCharacterId })
    }
  }
})

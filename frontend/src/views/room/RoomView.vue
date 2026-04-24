<template>
  <div class="page-shell room-page">
    <section v-if="roomStore.currentRoom" class="room-overview surface-panel grain-overlay">
      <div class="room-overview__main">
        <p class="section-eyebrow">房间准备区</p>
        <h1 class="page-title">{{ roomStore.currentRoom.name }}</h1>
        <p class="page-subtitle">房间码 {{ roomStore.currentRoom.room_code }}。准备就绪后由房主开局。</p>
      </div>

      <div class="room-overview__meta">
        <article>
          <span>状态</span>
          <strong>{{ roomStatusText }}</strong>
        </article>
        <article>
          <span>盲注</span>
          <strong>{{ roomStore.currentRoom.small_blind }}/{{ roomStore.currentRoom.big_blind }}</strong>
        </article>
        <article>
          <span>人数</span>
          <strong>{{ roomStore.players.length }}/{{ roomStore.currentRoom.max_players }}</strong>
        </article>
      </div>
    </section>

    <p v-if="errorMessage" class="feedback-banner error">{{ errorMessage }}</p>
    <p v-if="successMessage" class="feedback-banner success">{{ successMessage }}</p>

    <section class="room-content">
      <article class="seat-area surface-panel">
        <div class="section-head">
          <div>
            <p class="section-eyebrow">席位总览</p>
            <h2>当前桌面</h2>
          </div>
          <BaseButton variant="secondary" :loading="loading" @click="refreshRoom">刷新</BaseButton>
        </div>

        <div class="seat-grid">
          <article
            v-for="player in roomStore.players"
            :key="player.seat_no"
            class="seat-card"
            :class="{ 'seat-card--owner': player.is_owner, 'seat-card--self': player.user_id === authStore.user?.id }"
          >
            <div class="seat-card__top">
              <span class="capsule">座位 {{ player.seat_no + 1 }}</span>
              <span v-if="player.is_owner" class="capsule status-warning">房主</span>
            </div>

            <div class="seat-card__identity">
              <img v-if="player.avatar_url" :src="player.avatar_url" :alt="player.display_name" class="seat-card__portrait" />
              <BaseAvatar v-else :name="player.display_name" size="lg" />

              <div>
                <h3>{{ player.display_name }}</h3>
                <p>{{ player.is_ai ? (player.ai_title || 'AI 对手') : '真人玩家' }}</p>
              </div>
            </div>

            <div v-if="player.is_ai" class="seat-card__ai-meta">
              <div class="seat-card__chips">
                <span>积分 {{ player.ai_rating ?? 1200 }}</span>
                <span>筹码 {{ player.ai_chips ?? 10000 }}</span>
              </div>
              <div v-if="player.ai_personality_tags?.length" class="tag-row">
                <span v-for="tag in player.ai_personality_tags" :key="tag" class="tag-chip">{{ tag }}</span>
              </div>
              <p v-if="player.ai_description" class="seat-card__desc">{{ player.ai_description }}</p>
            </div>

            <div class="seat-card__status">
              <span class="capsule">筹码 {{ player.current_stack ?? roomStore.currentRoom.initial_stack }}</span>
              <span :class="['capsule', player.is_ready ? 'status-success' : '']">
                {{ player.is_ready ? '已准备' : '未准备' }}
              </span>
            </div>
          </article>

          <article v-for="seat in emptySeats" :key="`empty-${seat}`" class="seat-card seat-card--empty">
            <div class="seat-card__top">
              <span class="capsule">座位 {{ seat }}</span>
            </div>

            <div class="seat-card__identity">
              <div class="seat-card__placeholder">+</div>
              <div>
                <h3>空座位</h3>
                <p>等待真人玩家或 AI 入座</p>
              </div>
            </div>
          </article>
        </div>
      </article>

      <aside class="room-sidebar">
        <article class="room-actions surface-panel">
          <div class="section-head section-head--stack">
            <div>
              <p class="section-eyebrow">开局条件</p>
              <h2>操作区</h2>
            </div>
          </div>

          <div class="room-actions__buttons">
            <BaseButton variant="secondary" full-width :disabled="loading" @click="leaveRoom">离开房间</BaseButton>

            <BaseButton v-if="isOwner && isSeated && !myPlayer?.is_ready" full-width :disabled="loading" @click="toggleReady">
              {{ loading ? '处理中...' : '准备下一局' }}
            </BaseButton>

            <BaseButton v-else-if="isOwner" full-width :disabled="loading || !canStart" @click="startGame">
              {{ loading ? '处理中...' : '开始游戏' }}
            </BaseButton>

            <BaseButton v-else-if="isSeated" full-width :disabled="loading" @click="toggleReady">
              {{ myPlayer?.is_ready ? '取消准备' : '准备就绪' }}
            </BaseButton>

            <BaseButton v-else full-width :disabled="loading || !canJoin" @click="joinCurrentRoom">
              {{ loading ? '加入中...' : '加入房间' }}
            </BaseButton>

          </div>

          <p class="room-actions__hint">{{ actionHint }}</p>
        </article>

        <article class="invite-panel surface-panel">
          <div class="section-head section-head--stack">
            <div>
              <p class="section-eyebrow">在线玩家</p>
              <h2>邀请入座</h2>
            </div>
          </div>

          <div v-if="inviteCandidates.length === 0" class="empty-ai">当前没有可邀请的在线玩家。</div>
          <div v-else class="online-list">
            <article v-for="user in inviteCandidates" :key="user.id" class="online-player">
              <div>
                <strong>{{ user.username }}</strong>
                <p>{{ user.email }}</p>
              </div>
              <BaseButton size="sm" variant="secondary" :disabled="loading" @click="inviteUser(user.id)">邀请</BaseButton>
            </article>
          </div>
        </article>

        <article v-if="isOwner" class="ai-panel surface-panel">
          <div class="section-head section-head--stack">
            <div>
              <p class="section-eyebrow">AI 角色库</p>
              <h2>自由添加对手</h2>
            </div>
          </div>

          <div v-if="selectableAIs.length === 0" class="empty-ai">当前没有可添加的 AI，可能已经全部入座或房间已满。</div>

          <div v-else class="ai-grid">
            <article v-for="ai in selectableAIs" :key="ai.id" class="ai-card">
              <img v-if="ai.avatar_url" :src="ai.avatar_url" :alt="ai.name" class="ai-card__portrait" />

              <div class="ai-card__body">
                <div class="ai-card__headline">
                  <div>
                    <h3>{{ ai.name }}</h3>
                    <p>{{ ai.title || '策略角色' }}</p>
                  </div>
                  <span class="capsule">难度 {{ ai.difficulty }}</span>
                </div>

                <div class="ai-card__stats">
                  <span>积分 {{ ai.rating }}</span>
                  <span>筹码 {{ ai.chips }}</span>
                  <span>战绩 {{ ai.wins }}/{{ ai.total_games }}</span>
                </div>

                <div v-if="ai.personality_tags?.length" class="tag-row">
                  <span v-for="tag in ai.personality_tags" :key="`${ai.id}-${tag}`" class="tag-chip">{{ tag }}</span>
                </div>

                <p class="ai-card__desc">{{ ai.description || ai.strategy_profile?.summary || '暂无策略描述。' }}</p>

                <BaseButton variant="secondary" full-width :disabled="loading || roomFull" @click="addAI(ai.id)">
                  添加到房间
                </BaseButton>
              </div>
            </article>
          </div>
        </article>
      </aside>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import BaseAvatar from '@/components/BaseAvatar.vue'
import BaseButton from '@/components/BaseButton.vue'
import request from '@/api/request'
import ws from '@/api/websocket'
import { useAuthStore } from '@/stores/auth'
import { useRoomStore } from '@/stores/room'

type AICharacter = {
  id: number
  name: string
  title?: string | null
  description?: string | null
  personality_tags?: string[]
  strategy_profile?: Record<string, any>
  rating: number
  chips: number
  total_games: number
  wins: number
  difficulty: number
  avatar_url?: string | null
}

type OnlineUser = {
  id: number
  username: string
  email: string
}

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const roomStore = useRoomStore()

const loading = ref(false)
const errorMessage = ref('')
const successMessage = ref('')
const availableAIs = ref<AICharacter[]>([])
const onlineUsers = ref<OnlineUser[]>([])
const roomPollTimer = ref<number | null>(null)

const roomId = computed(() => {
  const parsed = Number(route.params.roomId)
  return Number.isInteger(parsed) && parsed > 0 ? parsed : null
})
const isOwner = computed(() => roomStore.currentRoom?.owner_user_id === authStore.user?.id)
const myPlayer = computed(() => roomStore.players.find((player) => player.user_id === authStore.user?.id) || null)
const isSeated = computed(() => Boolean(myPlayer.value))
const roomFull = computed(() => roomStore.players.length >= (roomStore.currentRoom?.max_players || 0))
const occupiedAIIds = computed(() => new Set(roomStore.players.filter((player) => player.is_ai && player.ai_id).map((player) => player.ai_id)))
const selectableAIs = computed(() => availableAIs.value.filter((ai) => !occupiedAIIds.value.has(ai.id)))
const seatedUserIds = computed(() => new Set(roomStore.players.filter((player) => player.user_id).map((player) => player.user_id)))
const inviteCandidates = computed(() => onlineUsers.value.filter((user) => !seatedUserIds.value.has(user.id)))
const emptySeats = computed(() => {
  const maxPlayers = roomStore.currentRoom?.max_players || 0
  const occupied = new Set(roomStore.players.map((player) => player.seat_no + 1))
  return Array.from({ length: maxPlayers }, (_, index) => index + 1).filter((seat) => !occupied.has(seat))
})
const canStart = computed(() => (
  roomStore.currentRoom?.status === 'waiting'
  && !roomStore.currentRoom?.current_game_id
  && roomStore.players.length >= 2
  && roomStore.players.every((player) => player.is_ai || player.is_ready)
))
const canJoin = computed(() => {
  if (!roomStore.currentRoom || isSeated.value) return false
  if (!['waiting', 'playing'].includes(roomStore.currentRoom.status)) return false
  return roomStore.players.length < roomStore.currentRoom.max_players
})
const roomStatusText = computed(() => {
  switch (roomStore.currentRoom?.status) {
    case 'playing':
      return '进行中'
    case 'closed':
      return '已关闭'
    default:
      return '等待中'
  }
})
const actionHint = computed(() => {
  if (isOwner.value) {
    if (isSeated.value && !myPlayer.value?.is_ready) {
      return '你还未准备。所有玩家准备后，由房主手动开局。'
    }
    return canStart.value ? '真人玩家都已准备，房主可以手动开局。' : '至少需要两名玩家，且所有真人玩家都准备后才能开始。'
  }
  if (isSeated.value) {
    return myPlayer.value?.is_ready ? '你已经准备，等待房主开局。' : '点准备后进入等待状态，所有玩家准备完成后由房主开局。'
  }
  return canJoin.value ? '当前仍有空位，可以直接入座。' : '房间暂时不能加入，请等待本局结束或有人离座。'
})

onMounted(async () => {
  if (roomId.value === null) {
    router.replace('/lobby')
    return
  }
  await refreshRoom()
  await fetchAvailableAIs()
  await fetchOnlineUsers()
  setupRealtime()
  startRoomPolling()
})

onUnmounted(() => {
  teardownRealtime()
  stopRoomPolling()
})

async function refreshRoom() {
  if (roomId.value === null) {
    handleClosedRoom()
    return
  }
  loading.value = true
  errorMessage.value = ''

  try {
    const room = await roomStore.fetchRoom(roomId.value)
    if (room.status === 'closed') {
      handleClosedRoom()
      return
    }
    const amSeated = Array.isArray(room.players) && room.players.some((player: any) => player.user_id === authStore.user?.id)
    if (room.status === 'playing' && room.current_game_id && amSeated) {
      router.replace(`/games/${room.current_game_id}`)
    }
  } catch (error) {
    if (axios.isAxiosError(error)) {
      if (isClosedRoomError(error)) {
        handleClosedRoom()
        return
      }
      errorMessage.value = error.response?.data?.detail || '加载房间失败。'
    } else {
      errorMessage.value = '加载房间失败。'
    }
  } finally {
    loading.value = false
  }
}

async function syncRoomSilently() {
  if (roomId.value === null) return
  try {
    const room = await roomStore.fetchRoom(roomId.value)
    if (room.status === 'closed') {
      handleClosedRoom()
      return
    }
    const amSeated = Array.isArray(room.players) && room.players.some((player: any) => player.user_id === authStore.user?.id)
    if (room.status === 'playing' && room.current_game_id && amSeated) {
      router.replace(`/games/${room.current_game_id}`)
    }
  } catch {
    // Manual refresh still surfaces errors. Polling should not interrupt play.
  }
}

function startRoomPolling() {
  stopRoomPolling()
  roomPollTimer.value = window.setInterval(() => {
    void syncRoomSilently()
    void fetchOnlineUsers()
  }, 1500)
}

function stopRoomPolling() {
  if (roomPollTimer.value !== null) {
    window.clearInterval(roomPollTimer.value)
    roomPollTimer.value = null
  }
}

function setupRealtime() {
  if (roomId.value === null) return
  const token = localStorage.getItem('access_token')

  ws.on('room_update', handleRoomUpdate)
  ws.on('room_closed', handleRoomClosed)
  ws.connect(roomId.value, token || undefined).catch(() => {
    // Keep manual refresh usable even if websocket handshake fails.
  })
}

function teardownRealtime() {
  ws.off('room_update', handleRoomUpdate)
  ws.off('room_closed', handleRoomClosed)
  ws.disconnect()
}

function handleRoomUpdate(snapshot: any) {
  if (!snapshot || snapshot.id !== roomId.value) return
  if (snapshot.status === 'closed') {
    handleClosedRoom()
    return
  }
  roomStore.applyRoomSnapshot(snapshot)
  void fetchOnlineUsers()
  const amSeated = Array.isArray(snapshot.players) && snapshot.players.some((player: any) => player.user_id === authStore.user?.id)
  if (snapshot.status === 'playing' && snapshot.current_game_id && amSeated) {
    router.replace(`/games/${snapshot.current_game_id}`)
  }
}

function handleRoomClosed(payload: any) {
  if (!payload || payload.room_id !== roomId.value) return
  window.alert(payload.reason || '房间已解散。')
  handleClosedRoom()
}

function handleClosedRoom() {
  stopRoomPolling()
  teardownRealtime()
  roomStore.currentRoom = null
  roomStore.players = []
  router.replace('/lobby')
}

function isClosedRoomError(error: unknown) {
  if (!axios.isAxiosError(error)) return false
  const detail = String(error.response?.data?.detail || '')
  return error.response?.status === 404
    || detail === 'Room is closed'
    || detail === 'Room is already closed'
    || detail === 'Not in this room'
}

async function fetchAvailableAIs() {
  try {
    availableAIs.value = await request.get('/ai')
  } catch {
    availableAIs.value = []
  }
}

async function fetchOnlineUsers() {
  try {
    onlineUsers.value = await request.get('/users/online')
  } catch {
    onlineUsers.value = []
  }
}

async function toggleReady() {
  if (roomId.value === null) {
    errorMessage.value = '房间编号无效。'
    return
  }
  if (!isSeated.value) {
    errorMessage.value = '你还没有入座，请先加入房间。'
    return
  }

  loading.value = true
  errorMessage.value = ''

  try {
    const result = await roomStore.toggleReady(roomId.value)
    if (result?.game_id) {
      router.push(`/games/${result.game_id}`)
    }
  } catch (error) {
    if (axios.isAxiosError(error)) {
      if (isClosedRoomError(error)) {
        handleClosedRoom()
        return
      }
      errorMessage.value = error.response?.data?.detail || '切换准备状态失败。'
    } else {
      errorMessage.value = '切换准备状态失败。'
    }
  } finally {
    loading.value = false
  }
}

async function joinCurrentRoom() {
  if (roomId.value === null) {
    errorMessage.value = '房间编号无效。'
    return
  }
  loading.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    const room = await roomStore.joinRoomById(roomId.value)
    if (room.join_status === 'pending') {
      successMessage.value = `已加入 ${room.name}，将在当前回合结束后自动入座。`
      return
    }
    successMessage.value = `已加入房间 ${room.name}`
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '加入房间失败。'
    } else {
      errorMessage.value = '加入房间失败。'
    }
  } finally {
    loading.value = false
  }
}

async function leaveRoom() {
  if (roomId.value === null) {
    router.push('/lobby')
    return
  }
  loading.value = true
  errorMessage.value = ''

  try {
    const dissolve = isOwner.value
      ? window.confirm('你是房主。确定解散房间并让所有玩家回到大厅？取消则仅退出并转让房主。')
      : false
    await roomStore.leaveRoom(roomId.value, dissolve)
    router.push('/lobby')
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '离开房间失败。'
    } else {
      errorMessage.value = '离开房间失败。'
    }
    loading.value = false
  }
}

async function startGame() {
  if (roomId.value === null) {
    errorMessage.value = '房间编号无效。'
    return
  }
  loading.value = true
  errorMessage.value = ''

  try {
    const response = await request.post<{ game_id: number }>(`/rooms/${roomId.value}/start`)
    successMessage.value = '牌局已创建，正在进入牌桌。'
    router.push(`/games/${response.game_id}`)
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '开始游戏失败。'
    } else {
      errorMessage.value = '开始游戏失败。'
    }
  } finally {
    loading.value = false
  }
}

async function addAI(aiId: number) {
  if (roomId.value === null) {
    errorMessage.value = '房间编号无效。'
    return
  }
  loading.value = true
  errorMessage.value = ''

  try {
    await roomStore.addAI(roomId.value, aiId)
    successMessage.value = 'AI 已加入房间。'
    await syncRoomSilently()
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '添加 AI 失败。'
    } else {
      errorMessage.value = '添加 AI 失败。'
    }
  } finally {
    loading.value = false
  }
}

async function inviteUser(userId: number) {
  if (roomId.value === null) {
    errorMessage.value = '房间编号无效。'
    return
  }
  loading.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    await request.post(`/rooms/${roomId.value}/invite`, { user_id: userId })
    successMessage.value = '邀请已发送。'
    await fetchOnlineUsers()
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '发送邀请失败。'
    } else {
      errorMessage.value = '发送邀请失败。'
    }
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.room-page {
  gap: var(--space-6);
}

.room-overview {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(320px, 0.9fr);
  gap: var(--space-5);
  padding: clamp(1.4rem, 3vw, 2.2rem);
}

.room-overview__meta {
  display: grid;
  gap: var(--space-3);
}

.room-overview__meta article {
  padding: var(--space-4);
  border-radius: var(--radius-md);
  background: color-mix(in oklab, var(--bg-canvas) 62%, black);
}

.room-overview__meta span {
  display: block;
  color: var(--text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.12em;
}

.room-overview__meta strong {
  display: block;
  margin-top: var(--space-2);
  font-family: var(--font-number);
  font-size: var(--text-xl);
}

.room-content {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(340px, 0.85fr);
  gap: var(--space-5);
}

.seat-area,
.room-actions,
.invite-panel,
.ai-panel {
  padding: var(--space-5);
}

.section-head {
  display: flex;
  justify-content: space-between;
  gap: var(--space-4);
  align-items: end;
}

.section-head h2 {
  margin-top: var(--space-3);
  font-family: var(--font-display);
  font-size: clamp(1.6rem, 2.8vw, 2.2rem);
}

.section-head--stack {
  align-items: start;
}

.seat-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--space-4);
  margin-top: var(--space-5);
}

.seat-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  padding: var(--space-4);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  background: color-mix(in oklab, var(--bg-canvas) 64%, black);
}

.seat-card--owner {
  border-color: var(--border-strong);
}

.seat-card--self {
  background: color-mix(in oklab, var(--brand-gold) 5%, var(--bg-canvas));
}

.seat-card--empty {
  border-style: dashed;
  opacity: 0.8;
}

.seat-card__top,
.seat-card__chips {
  display: flex;
  justify-content: space-between;
  gap: var(--space-3);
}

.seat-card__identity {
  display: flex;
  gap: var(--space-3);
  align-items: center;
}

.seat-card__portrait {
  width: 4rem;
  height: 4rem;
  border-radius: 50%;
  object-fit: cover;
  border: 1px solid color-mix(in oklab, var(--brand-gold) 30%, transparent);
}

.seat-card__identity h3 {
  font-size: var(--text-lg);
}

.seat-card__identity p,
.seat-card__desc {
  margin-top: var(--space-1);
  color: var(--text-secondary);
  font-size: var(--text-sm);
}

.seat-card__placeholder {
  display: grid;
  place-items: center;
  width: 4rem;
  height: 4rem;
  border: 1px dashed var(--border-default);
  border-radius: 50%;
  color: var(--text-muted);
  font-size: 1.5rem;
}

.seat-card__ai-meta {
  display: grid;
  gap: var(--space-2);
}

.room-sidebar {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}

.room-actions__buttons {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  margin-top: var(--space-5);
}

.room-actions__hint,
.empty-ai {
  margin-top: var(--space-4);
  color: var(--text-secondary);
}

.ai-grid {
  display: grid;
  gap: var(--space-4);
  margin-top: var(--space-5);
}

.online-list {
  display: grid;
  gap: var(--space-3);
  margin-top: var(--space-5);
}

.online-player {
  display: flex;
  justify-content: space-between;
  gap: var(--space-3);
  align-items: center;
  padding: var(--space-3);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  background: color-mix(in oklab, var(--bg-canvas) 64%, black);
}

.online-player p {
  margin-top: var(--space-1);
  color: var(--text-muted);
  font-size: var(--text-xs);
}

.ai-card {
  display: grid;
  grid-template-columns: 5.5rem minmax(0, 1fr);
  gap: var(--space-4);
  padding: var(--space-4);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  background:
    linear-gradient(155deg, color-mix(in oklab, var(--brand-wine) 16%, transparent), transparent 55%),
    color-mix(in oklab, var(--bg-canvas) 68%, black);
}

.ai-card__portrait {
  width: 100%;
  aspect-ratio: 1;
  object-fit: cover;
  border-radius: 1.2rem;
  border: 1px solid color-mix(in oklab, var(--brand-gold) 30%, transparent);
}

.ai-card__body {
  display: grid;
  gap: var(--space-3);
}

.ai-card__headline {
  display: flex;
  justify-content: space-between;
  gap: var(--space-3);
  align-items: start;
}

.ai-card__headline h3 {
  font-size: var(--text-lg);
}

.ai-card__headline p,
.ai-card__desc,
.ai-card__stats {
  color: var(--text-secondary);
  font-size: var(--text-sm);
}

.ai-card__stats,
.tag-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.tag-chip {
  padding: 0.35rem 0.7rem;
  border-radius: 999px;
  background: color-mix(in oklab, var(--brand-gold) 12%, transparent);
  color: var(--brand-gold);
  font-size: 0.75rem;
  letter-spacing: 0.04em;
}

@media (max-width: 1100px) {
  .room-overview,
  .room-content {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .section-head,
  .ai-card,
  .ai-card__headline {
    grid-template-columns: 1fr;
    flex-direction: column;
    align-items: stretch;
  }
}
</style>

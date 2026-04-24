<template>
  <div class="page-shell lobby-page">
    <section class="lobby-hero surface-panel grain-overlay">
      <div class="lobby-hero__intro">
        <p class="section-eyebrow">酒馆大厅</p>
        <h1 class="page-title">选择牌局，准备入座。</h1>
        <p class="page-subtitle">创建房间、输入房间码，或加入公开牌局。</p>
      </div>

      <div class="lobby-hero__showcase" aria-label="牌局席位概览">
        <div class="lobby-hero__cast" aria-hidden="true">
          <img src="/assets/featured/character-2.png" alt="" />
          <img src="/assets/featured/character-4.png" alt="" />
          <img src="/assets/featured/character-6.png" alt="" />
        </div>
        <div class="lobby-hero__stats">
          <article>
            <span>当前玩家</span>
            <strong>{{ authStore.user?.username || '未登录' }}</strong>
          </article>
          <article>
            <span>公开房间</span>
            <strong>{{ lobbyStore.rooms.length }}</strong>
          </article>
          <article>
            <span>快速入口</span>
            <strong>创建 / 加入</strong>
          </article>
        </div>
      </div>
    </section>

    <section class="lobby-toolbar surface-panel">
      <div class="toolbar-block">
        <span class="toolbar-title">建房与入座</span>
        <p>开一桌新牌局，或用房间码直接加入。</p>
      </div>

      <div class="toolbar-actions">
        <BaseButton size="lg" @click="showCreate = true">创建房间</BaseButton>

        <div class="quick-join">
          <BaseInput
            v-model="roomCode"
            label="房间码"
            placeholder="例如 A1B2C3D4"
            hint="输入房间码后直接加入。"
          />
          <BaseButton variant="secondary" size="lg" :loading="joining" @click="joinRoomByCode">
            加入房间
          </BaseButton>
        </div>
      </div>
    </section>

    <p v-if="errorMessage" class="feedback-banner error">{{ errorMessage }}</p>
    <p v-else-if="successMessage" class="feedback-banner success">{{ successMessage }}</p>

    <section class="rooms-section">
      <div class="rooms-section__head">
        <div>
          <p class="section-eyebrow">公开牌局</p>
          <h2>等待中的房间</h2>
        </div>
        <BaseButton variant="secondary" :loading="lobbyStore.loading" @click="refreshRooms">
          刷新列表
        </BaseButton>
      </div>

      <div v-if="lobbyStore.loading" class="empty-state surface-panel">正在整理大厅房间列表...</div>
      <div v-else-if="lobbyStore.rooms.length === 0" class="empty-state surface-panel">当前还没有公开房间，你可以先创建一桌。</div>
      <div v-else class="room-grid">
        <article v-for="room in lobbyStore.rooms" :key="room.id" class="room-card surface-panel">
          <div class="room-card__head">
            <div>
              <h3>{{ room.name }}</h3>
              <p>房间码 {{ room.room_code }}</p>
            </div>
            <span :class="['capsule', room.status === 'playing' ? 'status-warning' : 'status-success']">
              {{ room.status === 'playing' ? '进行中' : '等待中' }}
            </span>
          </div>

          <dl class="room-card__meta">
            <div>
              <dt>玩家</dt>
              <dd>{{ room.player_count }}/{{ room.max_players }}</dd>
            </div>
            <div>
              <dt>盲注</dt>
              <dd>{{ room.small_blind }}/{{ room.big_blind }}</dd>
            </div>
            <div>
              <dt>初始筹码</dt>
              <dd>{{ room.initial_stack }}</dd>
            </div>
          </dl>

          <div class="room-card__actions">
            <BaseButton variant="secondary" full-width @click="enterRoom(room.id)">查看房间</BaseButton>
            <BaseButton
              full-width
              :disabled="joining || room.status !== 'waiting'"
              @click="joinPublicRoom(room.room_code)"
            >
              直接加入
            </BaseButton>
            <BaseButton
              v-if="room.status === 'waiting' && room.owner_user_id === authStore.user?.id"
              variant="danger"
              full-width
              :loading="closingRoomId === room.id"
              :disabled="joining || closingRoomId !== null"
              @click="forceCloseRoom(room)"
            >
              强制关闭
            </BaseButton>
          </div>
        </article>
      </div>
    </section>

    <div v-if="showCreate" class="dialog-shell" @click.self="showCreate = false">
      <div class="dialog-card surface-panel grain-overlay">
        <div class="dialog-card__head">
          <p class="section-eyebrow">新建房间</p>
          <h2>设置这一桌的规则</h2>
        </div>

        <form class="create-form" @submit.prevent="createRoom">
          <BaseInput v-model="newRoom.name" label="房间名称" placeholder="例如：璃月夜谈局" required />

          <div class="create-form__grid">
            <BaseInput v-model="newRoom.max_players" type="number" label="最大人数" />
            <BaseInput v-model="newRoom.initial_stack" type="number" label="初始筹码" />
            <BaseInput v-model="newRoom.small_blind" type="number" label="小盲" />
            <BaseInput v-model="newRoom.big_blind" type="number" label="大盲" />
          </div>

          <div class="dialog-card__actions">
            <BaseButton variant="ghost" @click="showCreate = false">取消</BaseButton>
            <BaseButton type="submit" :loading="creating">
              {{ creating ? '创建中...' : '创建并进入' }}
            </BaseButton>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import BaseButton from '@/components/BaseButton.vue'
import BaseInput from '@/components/BaseInput.vue'
import { useAuthStore } from '@/stores/auth'
import { useLobbyStore } from '@/stores/lobby'
import { useRoomStore } from '@/stores/room'

const router = useRouter()
const authStore = useAuthStore()
const lobbyStore = useLobbyStore()
const roomStore = useRoomStore()

const roomCode = ref('')
const showCreate = ref(false)
const joining = ref(false)
const creating = ref(false)
const closingRoomId = ref<number | null>(null)
const errorMessage = ref('')
const successMessage = ref('')
const newRoom = ref({
  name: '',
  room_type: 'casual',
  max_players: 6,
  small_blind: 10,
  big_blind: 20,
  initial_stack: 1000,
})

onMounted(() => {
  refreshRooms()
})

async function refreshRooms() {
  errorMessage.value = ''
  await lobbyStore.fetchRooms()
}

async function joinRoomByCode() {
  if (!roomCode.value) return
  await joinPublicRoom(roomCode.value)
}

async function joinPublicRoom(code: string) {
  joining.value = true
  errorMessage.value = ''
  successMessage.value = ''

  try {
    const room = await roomStore.joinRoom(code)
    successMessage.value = `已进入房间 ${room.name}`
    router.push(`/rooms/${room.id}`)
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '加入房间失败。'
    } else {
      errorMessage.value = '加入房间失败。'
    }
  } finally {
    joining.value = false
  }
}

async function createRoom() {
  creating.value = true
  errorMessage.value = ''

  try {
    const room = await roomStore.createRoom({
      ...newRoom.value,
      max_players: Number(newRoom.value.max_players),
      small_blind: Number(newRoom.value.small_blind),
      big_blind: Number(newRoom.value.big_blind),
      initial_stack: Number(newRoom.value.initial_stack),
    })
    showCreate.value = false
    router.push(`/rooms/${room.id}`)
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '创建房间失败。'
    } else {
      errorMessage.value = '创建房间失败。'
    }
  } finally {
    creating.value = false
  }
}

function enterRoom(roomId: number) {
  router.push(`/rooms/${roomId}`)
}

async function forceCloseRoom(room: any) {
  if (room.status !== 'waiting' || room.owner_user_id !== authStore.user?.id || closingRoomId.value !== null) return
  const confirmed = window.confirm(`确认强制关闭房间「${room.name}」吗？房间内等待中的玩家会被移出。`)
  if (!confirmed) return

  closingRoomId.value = room.id
  errorMessage.value = ''
  successMessage.value = ''

  try {
    await lobbyStore.forceCloseRoom(room.id)
    successMessage.value = `已关闭房间 ${room.name}`
    await refreshRooms()
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '关闭房间失败。'
    } else {
      errorMessage.value = '关闭房间失败。'
    }
  } finally {
    closingRoomId.value = null
  }
}
</script>

<style lang="scss" scoped>
.lobby-page {
  gap: var(--space-6);
}

.lobby-hero {
  position: relative;
  overflow: hidden;
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(360px, 0.95fr);
  gap: var(--space-6);
  padding: clamp(1.4rem, 3vw, 2.2rem);
}

.lobby-hero::after {
  content: "";
  position: absolute;
  inset: auto 4% 8% 48%;
  height: 36%;
  border-top: 1px solid color-mix(in oklab, var(--brand-gold) 28%, transparent);
  background: color-mix(in oklab, var(--brand-gold) 7%, transparent);
  transform: skewX(-12deg);
  pointer-events: none;
}

.lobby-hero__intro {
  position: relative;
  z-index: 1;
  align-self: center;
}

.lobby-hero__showcase {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-rows: minmax(17rem, 1fr) auto;
  gap: var(--space-3);
  min-height: 25rem;
}

.lobby-hero__cast {
  position: relative;
  min-height: 17rem;
  pointer-events: none;
}

.lobby-hero__cast img {
  position: absolute;
  bottom: 0;
  width: min(42%, 13.5rem);
  height: 23rem;
  object-fit: cover;
  object-position: center 16%;
  filter: drop-shadow(0 26px 34px oklch(0 0 0 / 0.36));
}

.lobby-hero__cast img:nth-child(1) {
  left: 0;
  transform: rotate(-6deg);
}

.lobby-hero__cast img:nth-child(2) {
  left: 30%;
  z-index: 2;
  height: 25rem;
}

.lobby-hero__cast img:nth-child(3) {
  right: 0;
  transform: rotate(5deg);
}

.lobby-hero__stats {
  position: relative;
  z-index: 3;
  width: 100%;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-2);
}

.lobby-hero__stats article {
  padding: var(--space-4);
  border: 1px solid var(--border-subtle);
  border-radius: 8px;
  background: color-mix(in oklab, var(--bg-canvas) 82%, black);
  box-shadow: 0 18px 34px oklch(0 0 0 / 0.18);
}

.lobby-hero__stats span {
  display: block;
  color: var(--text-muted);
  font-size: var(--text-xs);
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.lobby-hero__stats strong {
  display: block;
  margin-top: var(--space-2);
  font-family: var(--font-display);
  font-size: var(--text-xl);
}

.lobby-toolbar {
  display: grid;
  grid-template-columns: 280px minmax(0, 1fr);
  gap: var(--space-5);
  padding: var(--space-5);
}

.toolbar-title {
  display: block;
  font-family: var(--font-display);
  font-size: var(--text-xl);
}

.toolbar-block p {
  margin-top: var(--space-2);
  color: var(--text-secondary);
  font-size: var(--text-sm);
}

.toolbar-actions {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: var(--space-4);
  align-items: end;
}

.quick-join {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: var(--space-3);
  align-items: end;
}

.rooms-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.rooms-section__head {
  display: flex;
  justify-content: space-between;
  gap: var(--space-4);
  align-items: end;
}

.rooms-section__head h2 {
  margin-top: var(--space-3);
  font-family: var(--font-display);
  font-size: clamp(1.8rem, 3vw, 2.4rem);
}

.room-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(285px, 1fr));
  gap: var(--space-4);
}

.room-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  padding: var(--space-5);
}

.room-card__head {
  display: flex;
  justify-content: space-between;
  gap: var(--space-3);
  align-items: start;
}

.room-card__head h3 {
  font-size: var(--text-xl);
}

.room-card__head p {
  margin-top: var(--space-1);
  color: var(--text-secondary);
}

.room-card__meta {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-3);
}

.room-card__meta div {
  padding: var(--space-3);
  border-radius: var(--radius-md);
  background: color-mix(in oklab, var(--bg-canvas) 64%, black);
}

.room-card__meta dt {
  color: var(--text-muted);
  font-size: var(--text-xs);
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.room-card__meta dd {
  margin-top: var(--space-2);
  font-family: var(--font-number);
  font-size: var(--text-lg);
}

.room-card__actions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
}

.room-card__actions > :last-child:nth-child(3) {
  grid-column: 1 / -1;
}

.empty-state {
  padding: var(--space-7);
  text-align: center;
  color: var(--text-secondary);
}

.dialog-shell {
  position: fixed;
  inset: 0;
  z-index: 30;
  display: grid;
  place-items: center;
  padding: var(--space-5);
  background: var(--bg-veil);
  backdrop-filter: blur(8px);
}

.dialog-card {
  width: min(100%, 720px);
  padding: clamp(1.4rem, 3vw, 2rem);
}

.dialog-card__head h2 {
  margin-top: var(--space-3);
  font-family: var(--font-display);
  font-size: clamp(1.8rem, 3vw, 2.4rem);
}

.create-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  margin-top: var(--space-5);
}

.create-form__grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
}

.dialog-card__actions {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
}

@media (max-width: 960px) {
  .lobby-hero,
  .lobby-toolbar {
    grid-template-columns: 1fr;
  }

  .lobby-hero__showcase {
    min-height: 24rem;
  }

  .lobby-hero::after {
    inset: auto 2rem 7% 2rem;
  }

  .toolbar-actions {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .quick-join,
  .create-form__grid,
  .room-card__meta,
  .room-card__actions {
    grid-template-columns: 1fr;
  }

  .rooms-section__head,
  .dialog-card__actions {
    flex-direction: column;
    align-items: stretch;
  }

  .lobby-hero__showcase {
    min-height: 27rem;
  }

  .lobby-hero__cast img {
    width: 45%;
    height: 18rem;
  }

  .lobby-hero__cast img:nth-child(2) {
    left: 27%;
    height: 20rem;
  }

  .lobby-hero__stats {
    grid-template-columns: 1fr;
  }
}
</style>

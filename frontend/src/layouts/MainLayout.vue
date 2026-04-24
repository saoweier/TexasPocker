<template>
  <div class="main-layout">
    <div class="main-layout__backdrop"></div>

    <header class="main-header">
      <div class="main-header__inner">
        <router-link to="/lobby" class="brand-lockup">
          <span class="brand-lockup__crest">GP</span>
          <div>
            <strong>Genshin Poker</strong>
            <span>牌桌大厅 / AI 对局</span>
          </div>
        </router-link>

        <nav class="header-nav">
          <router-link to="/lobby">大厅</router-link>
          <router-link to="/profile">我的档案</router-link>
          <router-link to="/stats">技术统计</router-link>
          <span class="header-nav__hint">长期积分、战绩与 AI 图鉴</span>
        </nav>

        <div v-if="authStore.isLoggedIn" class="header-user">
          <router-link to="/profile" class="header-user__avatar" aria-label="打开我的档案">
            <BaseAvatar :src="authStore.user?.avatar_url" :name="authStore.user?.username" size="sm" />
          </router-link>
          <div class="header-user__meta">
            <span>当前玩家</span>
            <strong>{{ authStore.user?.username }}</strong>
          </div>
          <button type="button" class="header-user__logout" @click="handleLogout">退出</button>
        </div>
      </div>
    </header>

    <main class="main-content">
      <slot />
    </main>

    <div v-if="roomSettlement" class="settlement-curtain" role="dialog" aria-modal="true" aria-labelledby="settlement-title">
      <section class="settlement-card">
        <div class="settlement-card__head">
          <p class="section-eyebrow">房间已结算</p>
          <h2 id="settlement-title">{{ roomSettlement.room_name }}</h2>
          <p>{{ roomSettlement.reason }}</p>
        </div>

        <div class="settlement-board">
          <span>公共牌</span>
          <div class="settlement-cards">
            <span v-for="card in roomSettlement.board_cards || []" :key="card" class="settlement-poker-card" :class="{ 'settlement-poker-card--red': isRedCard(card) }">
              {{ cardLabel(card) }}
            </span>
            <span v-if="!roomSettlement.board_cards?.length" class="settlement-empty-card">未摊牌</span>
          </div>
        </div>

        <div class="settlement-results">
          <article
            v-for="(player, index) in sortedSettlementPlayers"
            :key="`${player.seat_no}-${player.display_name}`"
            class="settlement-player"
            :class="{ 'settlement-player--winner': player.is_winner }"
          >
            <div>
              <span class="settlement-player__rank">#{{ player.rank_place || index + 1 }}</span>
              <span class="settlement-player__seat">座位 {{ player.seat_no + 1 }} {{ player.is_ai ? 'AI' : '玩家' }}</span>
              <strong>{{ player.display_name }}</strong>
              <p>{{ player.hand_rank_name || (player.result === 'winner' ? '弃牌获胜' : '未形成牌型') }}</p>
            </div>

            <div class="settlement-cards settlement-cards--hand">
              <span v-for="card in player.hole_cards || []" :key="`${player.seat_no}-${card}`" class="settlement-poker-card" :class="{ 'settlement-poker-card--red': isRedCard(card) }">
                {{ cardLabel(card) }}
              </span>
            </div>

            <div class="settlement-player__numbers">
              <span :class="player.profit_amount >= 0 ? 'profit-win' : 'profit-loss'">
                {{ player.profit_amount >= 0 ? '+' : '' }}{{ player.profit_amount }}
              </span>
              <small>剩余 {{ player.final_stack }}</small>
            </div>
          </article>
        </div>

        <div class="settlement-card__actions">
          <button type="button" class="settlement-action settlement-action--ghost" @click="roomSettlement = null">留在当前页</button>
          <button type="button" class="settlement-action" @click="goToLobbyAfterSettlement">返回大厅</button>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { GameWebSocket } from '@/api/websocket'
import BaseAvatar from '@/components/BaseAvatar.vue'

const router = useRouter()
const authStore = useAuthStore()
const globalWs = new GameWebSocket()
const roomSettlement = ref<any | null>(null)
const sortedSettlementPlayers = computed(() => {
  const players = roomSettlement.value?.players || []
  return [...players].sort((a, b) => {
    const profitDiff = (b.profit_amount || 0) - (a.profit_amount || 0)
    if (profitDiff !== 0) return profitDiff
    return (b.final_stack || 0) - (a.final_stack || 0)
  })
})

onMounted(() => {
  setupGlobalRealtime()
})

onUnmounted(() => {
  teardownGlobalRealtime()
})

watch(() => authStore.token, () => {
  teardownGlobalRealtime()
  setupGlobalRealtime()
})

function handleLogout() {
  teardownGlobalRealtime()
  authStore.logout()
  router.push('/login')
}

function setupGlobalRealtime() {
  const token = localStorage.getItem('access_token')
  if (!authStore.isLoggedIn || !token) return

  globalWs.on('room_invite', handleRoomInvite)
  globalWs.on('room_closed', handleRoomClosed)
  globalWs.connectUser(token).catch(() => {
    // The app remains usable; online invite delivery resumes after reconnect.
  })
}

function teardownGlobalRealtime() {
  globalWs.off('room_invite', handleRoomInvite)
  globalWs.off('room_closed', handleRoomClosed)
  globalWs.disconnect()
}

function handleRoomInvite(invite: any) {
  const roomId = Number(invite?.room_id)
  if (!Number.isInteger(roomId) || roomId <= 0) return

  const accepted = window.confirm(`${invite.inviter_name || '有玩家'}邀请你加入房间「${invite.room_name}」。是否前往？`)
  if (accepted) {
    router.push(`/rooms/${roomId}`)
  }
}

function handleRoomClosed(payload: any) {
  if (!payload?.room_id) return
  roomSettlement.value = payload
}

function goToLobbyAfterSettlement() {
  roomSettlement.value = null
  router.push('/lobby')
}

function cardLabel(card: string) {
  if (!card || card.length < 2) return card || '?'
  const rankMap: Record<string, string> = { T: '10' }
  const suitMap: Record<string, string> = { h: '♥', d: '♦', c: '♣', s: '♠' }
  const rank = rankMap[card[0]] || card[0]
  const suit = suitMap[card[1]?.toLowerCase()] || card[1]
  return `${rank}${suit}`
}

function isRedCard(card: string) {
  return ['h', 'd'].includes(card?.[1]?.toLowerCase())
}
</script>

<style lang="scss" scoped>
.main-layout {
  position: relative;
  min-height: 100vh;
}

.main-layout__backdrop {
  position: fixed;
  inset: 0;
  background:
    radial-gradient(circle at top, color-mix(in oklab, var(--brand-gold) 8%, transparent), transparent 24%),
    radial-gradient(circle at 90% 10%, color-mix(in oklab, var(--brand-wine) 12%, transparent), transparent 28%);
  pointer-events: none;
}

.main-header {
  position: sticky;
  top: 0;
  z-index: 10;
  border-bottom: 1px solid var(--border-subtle);
  background: color-mix(in oklab, var(--bg-canvas) 70%, black);
  backdrop-filter: blur(18px);
}

.main-header__inner {
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: center;
  gap: var(--space-4);
  width: min(calc(100% - 2rem), var(--content-max));
  min-height: 5.5rem;
  margin: 0 auto;
}

.brand-lockup {
  display: inline-flex;
  align-items: center;
  gap: var(--space-3);
}

.brand-lockup__crest {
  display: grid;
  place-items: center;
  width: 3rem;
  height: 3rem;
  border: 1px solid var(--border-strong);
  border-radius: 50%;
  background:
    radial-gradient(circle at 30% 30%, color-mix(in oklab, var(--brand-gold) 18%, transparent), transparent 48%),
    linear-gradient(160deg, color-mix(in oklab, var(--brand-wine) 74%, black), color-mix(in oklab, var(--table-rail) 78%, black));
  color: var(--brand-gold);
  font-family: var(--font-display);
  font-size: var(--text-sm);
  letter-spacing: 0.12em;
}

.brand-lockup strong {
  display: block;
  font-family: var(--font-display);
  font-size: var(--text-xl);
  color: var(--brand-cream);
}

.brand-lockup span:last-child {
  display: block;
  color: var(--text-muted);
  font-size: var(--text-xs);
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.header-nav {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  min-width: 0;
}

.header-nav a {
  display: inline-flex;
  align-items: center;
  min-height: 2.75rem;
  padding: 0 var(--space-4);
  border-radius: var(--radius-pill);
  color: var(--text-secondary);
  transition: background var(--duration-normal) var(--ease-out), color var(--duration-normal) var(--ease-out);
}

.header-nav a:hover,
.header-nav a.router-link-active {
  background: color-mix(in oklab, var(--brand-gold) 10%, transparent);
  color: var(--brand-gold);
}

.header-nav__hint {
  color: var(--text-soft);
  font-size: var(--text-sm);
}

.header-user {
  display: inline-flex;
  align-items: center;
  gap: var(--space-3);
}

.header-user__avatar {
  display: inline-flex;
}

.header-user__meta {
  text-align: right;
}

.header-user__meta span {
  display: block;
  color: var(--text-muted);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.12em;
}

.header-user__meta strong {
  font-size: var(--text-md);
}

.header-user__logout {
  min-height: 2.75rem;
  padding: 0 var(--space-4);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-pill);
  background: color-mix(in oklab, var(--bg-elevated) 84%, black);
  color: var(--text-primary);
}

.main-content {
  position: relative;
  z-index: 1;
  width: min(calc(100% - 2rem), var(--content-max));
  margin: 0 auto;
  padding: var(--space-6) 0 var(--space-8);
}

.settlement-curtain {
  position: fixed;
  inset: 0;
  z-index: 40;
  display: grid;
  place-items: center;
  padding: clamp(1rem, 3vw, 2.5rem);
  background:
    radial-gradient(circle at 20% 10%, color-mix(in oklab, var(--brand-gold) 16%, transparent), transparent 28%),
    linear-gradient(140deg, color-mix(in oklab, var(--bg-canvas) 78%, black), color-mix(in oklab, var(--brand-wine) 24%, var(--bg-canvas)));
  backdrop-filter: blur(10px);
}

.settlement-card {
  width: min(920px, 100%);
  max-height: min(86vh, 860px);
  overflow: auto;
  padding: clamp(1.25rem, 3vw, 2rem);
  border: 1px solid color-mix(in oklab, var(--brand-gold) 32%, transparent);
  border-radius: 1.6rem;
  background:
    linear-gradient(155deg, color-mix(in oklab, var(--brand-gold) 10%, transparent), transparent 44%),
    color-mix(in oklab, var(--bg-panel) 94%, black);
  box-shadow: 0 30px 80px color-mix(in oklab, black 42%, transparent);
  animation: settlementRise 260ms var(--ease-out) both;
}

.settlement-card__head {
  display: grid;
  gap: var(--space-2);
}

.settlement-card__head h2 {
  font-family: var(--font-display);
  font-size: clamp(2rem, 5vw, 3.8rem);
  color: var(--brand-cream);
}

.settlement-card__head p,
.settlement-board span,
.settlement-player p {
  color: var(--text-secondary);
}

.settlement-board {
  display: flex;
  justify-content: space-between;
  gap: var(--space-4);
  align-items: center;
  margin-top: var(--space-5);
  padding: var(--space-4);
  border-radius: var(--radius-lg);
  background: color-mix(in oklab, var(--table-rail) 34%, var(--bg-canvas));
}

.settlement-cards {
  display: flex;
  flex-wrap: wrap;
  gap: 0.55rem;
}

.settlement-cards--hand {
  justify-content: center;
}

.settlement-poker-card,
.settlement-empty-card {
  display: grid;
  place-items: center;
  min-width: 2.6rem;
  min-height: 3.5rem;
  padding: 0.35rem;
  border: 1px solid color-mix(in oklab, var(--brand-cream) 38%, transparent);
  border-radius: 0.7rem;
  background: linear-gradient(180deg, color-mix(in oklab, white 90%, var(--brand-cream)), #e4dac6);
  color: #1b1511;
  font-weight: 800;
  box-shadow: 0 10px 18px color-mix(in oklab, black 18%, transparent);
}

.settlement-poker-card--red {
  color: #a82029;
}

.settlement-empty-card {
  min-width: 5.5rem;
  background: color-mix(in oklab, var(--bg-canvas) 70%, black);
  color: var(--text-muted);
}

.settlement-results {
  display: grid;
  gap: var(--space-3);
  margin-top: var(--space-5);
}

.settlement-player {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto minmax(7rem, auto);
  gap: var(--space-4);
  align-items: center;
  padding: var(--space-4);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  background: color-mix(in oklab, var(--bg-canvas) 62%, black);
}

.settlement-player--winner {
  border-color: color-mix(in oklab, var(--brand-gold) 44%, transparent);
  background:
    linear-gradient(90deg, color-mix(in oklab, var(--brand-gold) 10%, transparent), transparent 60%),
    color-mix(in oklab, var(--bg-canvas) 62%, black);
}

.settlement-player__seat {
  display: block;
  color: var(--text-muted);
  font-size: var(--text-xs);
  letter-spacing: 0.08em;
  text-transform: uppercase;
}

.settlement-player__rank {
  display: inline-grid;
  place-items: center;
  min-width: 2.4rem;
  min-height: 1.8rem;
  margin-bottom: var(--space-2);
  padding: 0 0.55rem;
  border: 1px solid color-mix(in oklab, var(--brand-gold) 46%, transparent);
  border-radius: var(--radius-sm);
  background: color-mix(in oklab, var(--brand-gold) 16%, var(--bg-canvas));
  color: var(--brand-gold);
  font-family: var(--font-number);
  font-size: var(--text-sm);
  font-weight: 900;
}

.settlement-player strong {
  display: block;
  margin-top: var(--space-1);
  font-size: var(--text-lg);
}

.settlement-player__numbers {
  display: grid;
  justify-items: end;
  gap: var(--space-1);
  font-family: var(--font-number);
}

.settlement-player__numbers span {
  font-size: var(--text-xl);
  font-weight: 800;
}

.settlement-player__numbers small {
  color: var(--text-muted);
}

.profit-win {
  color: var(--success);
}

.profit-loss {
  color: var(--danger);
}

.settlement-card__actions {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-3);
  margin-top: var(--space-5);
}

.settlement-action {
  min-height: 2.8rem;
  padding: 0 var(--space-5);
  border: 1px solid color-mix(in oklab, var(--brand-gold) 40%, transparent);
  border-radius: var(--radius-pill);
  background: var(--brand-gold);
  color: var(--bg-canvas);
  font-weight: 800;
}

.settlement-action--ghost {
  background: transparent;
  color: var(--brand-gold);
}

@keyframes settlementRise {
  from {
    opacity: 0;
    transform: translateY(1rem) scale(0.985);
  }
  to {
    opacity: 1;
    transform: translateY(0) scale(1);
  }
}

@media (max-width: 920px) {
  .main-header__inner {
    grid-template-columns: 1fr;
    justify-items: stretch;
    padding: var(--space-3) 0;
  }

  .header-nav,
  .header-user {
    justify-content: space-between;
  }

  .header-nav__hint {
    display: none;
  }
}

@media (max-width: 640px) {
  .main-header__inner,
  .main-content {
    width: min(calc(100% - 1rem), 100%);
  }

  .header-nav,
  .header-user {
    flex-wrap: wrap;
  }

  .header-user__meta {
    text-align: left;
  }

  .settlement-player {
    grid-template-columns: 1fr;
  }

  .settlement-player__numbers {
    justify-items: start;
  }

  .settlement-board,
  .settlement-card__actions {
    align-items: stretch;
    flex-direction: column;
  }
}
</style>

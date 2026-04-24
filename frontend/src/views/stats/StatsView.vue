<template>
  <div class="page-shell stats-page">
    <section class="stats-hero surface-panel grain-overlay">
      <div>
        <p class="section-eyebrow">技术统计中心</p>
        <h1 class="page-title">长期积分、战绩与对局档案</h1>
        <p class="page-subtitle">这里汇总所有真人玩家和 AI 的历史积分、胜率、最近对局与收益表现。</p>
      </div>

      <BaseButton variant="secondary" :loading="loading" @click="loadStats">刷新统计</BaseButton>
    </section>

    <p v-if="errorMessage" class="feedback-banner error">{{ errorMessage }}</p>

    <section v-if="overview" class="summary-grid">
      <article class="summary-card surface-panel">
        <span>已完成牌局</span>
        <strong>{{ overview.summary.finished_hands }}</strong>
      </article>
      <article class="summary-card surface-panel">
        <span>活跃选手</span>
        <strong>{{ overview.summary.active_competitors }}</strong>
      </article>
      <article class="summary-card surface-panel">
        <span>最高积分</span>
        <strong>{{ overview.summary.best_rating }}</strong>
      </article>
      <article class="summary-card surface-panel">
        <span>参赛构成</span>
        <strong>{{ overview.summary.human_count }} 真人 / {{ overview.summary.ai_count }} AI</strong>
      </article>
    </section>

    <section v-if="overview?.summary.biggest_winner" class="spotlight surface-panel">
      <p class="section-eyebrow">收益领先者</p>
      <div class="spotlight__body">
        <div>
          <h2>{{ overview.summary.biggest_winner.name }}</h2>
          <p>
            {{ overview.summary.biggest_winner.kind === 'ai' ? 'AI 角色' : '真人玩家' }}
            <span v-if="overview.summary.biggest_winner.title"> · {{ overview.summary.biggest_winner.title }}</span>
          </p>
        </div>
        <div class="spotlight__stats">
          <span>累计收益 {{ signedNumber(overview.summary.biggest_winner.chips_delta) }}</span>
          <span>胜率 {{ overview.summary.biggest_winner.win_rate }}%</span>
          <span>冠军 {{ overview.summary.biggest_winner.wins }} 次</span>
        </div>
      </div>
    </section>

    <section class="stats-layout">
      <article class="leaderboard surface-panel">
        <div class="section-head">
          <div>
            <p class="section-eyebrow">排行榜</p>
            <h2>玩家与 AI 积分榜</h2>
          </div>
        </div>

        <div v-if="overview?.leaderboard?.length" class="leaderboard-list">
          <article v-for="entry in overview.leaderboard" :key="`${entry.kind}-${entry.id}`" class="leaderboard-item">
            <div class="leaderboard-item__main">
              <img v-if="entry.avatar_url" :src="entry.avatar_url" :alt="entry.name" class="leaderboard-item__avatar" />
              <div v-else class="leaderboard-item__avatar leaderboard-item__avatar--fallback">{{ entry.name.slice(0, 1) }}</div>

              <div>
                <div class="leaderboard-item__title">
                  <h3>{{ entry.name }}</h3>
                  <span class="capsule">{{ entry.kind === 'ai' ? 'AI' : '真人' }}</span>
                </div>
                <p>{{ entry.title || '标准牌手档案' }}</p>
                <div v-if="entry.personality_tags?.length" class="tag-row">
                  <span v-for="tag in entry.personality_tags" :key="`${entry.kind}-${entry.id}-${tag}`" class="tag-chip">{{ tag }}</span>
                </div>
              </div>
            </div>

            <div class="leaderboard-item__stats">
              <span>积分 {{ entry.rating }}</span>
              <span>筹码 {{ entry.chips }}</span>
              <span>胜率 {{ entry.win_rate }}%</span>
              <span>战绩 {{ entry.wins }}/{{ entry.total_games }}</span>
            </div>
          </article>
        </div>
      </article>

      <article class="history surface-panel">
        <div class="section-head">
          <div>
            <p class="section-eyebrow">近期牌局</p>
            <h2>结算记录</h2>
          </div>
        </div>

        <div v-if="overview?.recent_games?.length" class="history-list">
          <article v-for="game in overview.recent_games" :key="game.game_id" class="history-item">
            <div class="history-item__head">
              <div>
                <h3>手牌 #{{ game.hand_no }} · 房间 {{ game.room_id }}</h3>
                <p>底池 {{ game.pot_amount }} · 冠军 {{ game.winner_names.join(' / ') || '未结算' }}</p>
              </div>
              <div class="board-row">
                <span v-for="card in game.board_cards" :key="`${game.game_id}-${card}`" class="card-chip">{{ renderCard(card) }}</span>
              </div>
            </div>

            <div class="history-item__participants">
              <div v-for="player in game.participants" :key="`${game.game_id}-${player.seat_no}`" class="history-player">
                <strong>{{ player.name }}</strong>
                <span>{{ player.rank_place ? `第 ${player.rank_place} 名` : '未排名' }}</span>
                <span>{{ signedNumber(player.profit) }}</span>
                <span>{{ player.hand_rank_name || '未亮牌' }}</span>
              </div>
            </div>
          </article>
        </div>
      </article>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import axios from 'axios'
import request from '@/api/request'
import BaseButton from '@/components/BaseButton.vue'

type Overview = {
  summary: {
    finished_hands: number
    human_count: number
    ai_count: number
    active_competitors: number
    best_rating: number
    biggest_winner?: any
  }
  leaderboard: any[]
  recent_games: any[]
}

const loading = ref(false)
const errorMessage = ref('')
const overview = ref<Overview | null>(null)

onMounted(() => {
  void loadStats()
})

async function loadStats() {
  loading.value = true
  errorMessage.value = ''

  try {
    overview.value = await request.get('/stats/overview')
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '加载统计数据失败。'
    } else {
      errorMessage.value = '加载统计数据失败。'
    }
  } finally {
    loading.value = false
  }
}

function signedNumber(value: number) {
  return value > 0 ? `+${value}` : `${value}`
}

function renderCard(card: string) {
  if (!card) return ''
  const rank = card.slice(0, -1).toUpperCase()
  const suitCode = card.slice(-1).toLowerCase()
  const suitMap: Record<string, string> = { s: '♠', h: '♥', d: '♦', c: '♣' }
  return `${rank}${suitMap[suitCode] || ''}`
}
</script>

<style lang="scss" scoped>
.stats-page {
  gap: var(--space-6);
}

.stats-hero,
.spotlight,
.leaderboard,
.history {
  padding: var(--space-5);
}

.stats-hero {
  display: flex;
  align-items: end;
  justify-content: space-between;
  gap: var(--space-4);
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: var(--space-4);
}

.summary-card {
  display: grid;
  gap: var(--space-2);
  padding: var(--space-4);
}

.summary-card span {
  color: var(--text-muted);
  font-size: var(--text-sm);
}

.summary-card strong {
  font-family: var(--font-display);
  font-size: clamp(1.6rem, 2vw, 2.2rem);
}

.spotlight__body {
  display: flex;
  justify-content: space-between;
  gap: var(--space-4);
  align-items: center;
}

.spotlight__stats {
  display: grid;
  gap: var(--space-2);
  color: var(--text-secondary);
}

.stats-layout {
  display: grid;
  grid-template-columns: minmax(0, 0.95fr) minmax(0, 1.05fr);
  gap: var(--space-5);
}

.section-head h2 {
  margin-top: var(--space-3);
  font-family: var(--font-display);
  font-size: clamp(1.5rem, 2.4vw, 2rem);
}

.leaderboard-list,
.history-list {
  display: grid;
  gap: var(--space-4);
  margin-top: var(--space-5);
}

.leaderboard-item,
.history-item {
  padding: var(--space-4);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  background: color-mix(in oklab, var(--bg-canvas) 68%, black);
}

.leaderboard-item {
  display: grid;
  gap: var(--space-3);
}

.leaderboard-item__main {
  display: grid;
  grid-template-columns: 4rem minmax(0, 1fr);
  gap: var(--space-3);
}

.leaderboard-item__avatar {
  width: 4rem;
  height: 4rem;
  border-radius: 50%;
  object-fit: cover;
  border: 1px solid color-mix(in oklab, var(--brand-gold) 30%, transparent);
}

.leaderboard-item__avatar--fallback {
  display: grid;
  place-items: center;
  background: color-mix(in oklab, var(--brand-gold) 12%, transparent);
  color: var(--brand-gold);
  font-family: var(--font-display);
}

.leaderboard-item__title {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.leaderboard-item__main p,
.leaderboard-item__stats,
.history-item__head p,
.history-player span,
.spotlight p {
  color: var(--text-secondary);
}

.leaderboard-item__stats,
.tag-row,
.board-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.tag-chip,
.card-chip {
  padding: 0.35rem 0.7rem;
  border-radius: 999px;
  background: color-mix(in oklab, var(--brand-gold) 12%, transparent);
  color: var(--brand-gold);
  font-size: 0.75rem;
}

.history-item {
  display: grid;
  gap: var(--space-3);
}

.history-item__head {
  display: flex;
  justify-content: space-between;
  gap: var(--space-4);
  align-items: start;
}

.history-item__participants {
  display: grid;
  gap: var(--space-2);
}

.history-player {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) repeat(3, minmax(0, 1fr));
  gap: var(--space-3);
}

@media (max-width: 1100px) {
  .summary-grid,
  .stats-layout {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 720px) {
  .stats-hero,
  .spotlight__body,
  .history-item__head {
    flex-direction: column;
    align-items: stretch;
  }

  .history-player {
    display: flex;
    flex-wrap: wrap;
  }
}
</style>

<template>
  <div class="page-shell game-page">
    <header class="game-header">
      <div class="game-header__left">
        <p class="section-eyebrow">牌桌</p>
        <h1 class="page-title">{{ phaseText }}</h1>
      </div>
      <div class="game-header__right">
        <BaseButton variant="secondary" size="sm" :disabled="loading || aiThinking" @click="refreshGame">刷新</BaseButton>
        <BaseButton variant="secondary" size="sm" @click="backToRoom">返回房间</BaseButton>
        <BaseButton v-if="isRoomOwner && !showSettlement" variant="danger" size="sm" :disabled="preparingNextHand" @click="endBattle">结束对战</BaseButton>
        <BaseButton variant="danger" size="sm" @click="leaveCurrentRoom">退出牌桌</BaseButton>
      </div>
    </header>

    <div class="game-body">
      <!-- LEFT: Poker table (absolute core) -->
      <section class="game-table surface-panel">
        <div v-if="lastAction" class="action-banner" :class="[`action-banner--${lastAction.variant}`, { 'action-banner--ai': lastAction.isAi }]">
          <span v-if="lastAction.isAi" class="ai-action-badge">AI</span>
          <strong>{{ lastAction.displayName }}</strong>
          <span>{{ lastAction.label }}</span>
        </div>

        <div class="table-felt" :class="{ 'table-felt--pot-pulse': chipActionFx?.amount }">
          <div class="table-center">
            <div class="pot-display">
              <span>底池</span>
              <strong>{{ gameState?.pot_amount ?? 0 }}</strong>
              <div v-if="chipActionFx?.amount" class="pot-display__chips" :class="[`pot-display__chips--${chipActionFx.variant}`, `pot-display__chips--${chipActionFx.intensity}`]">
                <span v-for="chip in chipBurst(chipActionFx.amount, chipActionFx.variant)" :key="chip.key" class="flying-chip" :style="chip.style"></span>
              </div>
            </div>

            <transition-group name="card-pop" tag="div" class="card-row">
              <div
                v-for="card in communityCards"
                :key="card.key"
                class="poker-card"
                :class="{ 'poker-card--hidden': card.hidden, 'poker-card--red': card.red, 'poker-card--dealt': card.justRevealed }"
              >
                <template v-if="!card.hidden">
                  <span class="poker-card__rank">{{ card.rank }}</span>
                  <span class="poker-card__suit">{{ card.suit }}</span>
                </template>
                <template v-else>
                  <span class="poker-card__back">?</span>
                </template>
              </div>
            </transition-group>

            <div v-if="myCards.length > 0" class="hand-inline">
              <span class="hand-inline__label">你的手牌</span>
              <div class="card-row hand-inline__cards">
                <div v-for="card in playerHandCards" :key="card.key" class="poker-card" :class="{ 'poker-card--red': card.red }">
                  <span class="poker-card__rank">{{ card.rank }}</span>
                  <span class="poker-card__suit">{{ card.suit }}</span>
                </div>
              </div>
            </div>

            <div v-if="showSettlement && gameState?.winning_hand_name" class="settlement-label">
              <span class="capsule">{{ settlementTitle }} — {{ gameState.winning_hand_name }}</span>
            </div>
          </div>
        </div>

        <!-- Action panel directly under the table -->
        <div class="action-strip">
          <div class="action-strip__info">
            <span class="capsule" v-if="!showSettlement">{{ turnLabel }}</span>
            <span class="capsule" v-if="gameState?.my_seat_no !== null && gameState?.my_seat_no !== undefined">
              {{ mySeatLabel }}
            </span>
          </div>
          <div class="action-strip__grid">
            <BaseButton variant="secondary" :disabled="actionLocked" @click="submitAction('fold')">弃牌</BaseButton>
            <BaseButton variant="secondary" :disabled="actionLocked || !canCheck" @click="submitAction('check')">过牌</BaseButton>
            <BaseButton variant="secondary" :disabled="actionLocked || !canCall" @click="submitAction('call')">跟注 {{ callAmount }}</BaseButton>
            <BaseButton variant="secondary" :disabled="actionLocked || maxWagerAmount <= 0 || wagerAmount < minWagerAmount" @click="submitWagerAction">
              {{ wagerButtonText }}
            </BaseButton>
            <BaseButton size="lg" :disabled="actionLocked" @click="submitAction('all_in')">全下</BaseButton>
          </div>
          <div class="wager-builder">
            <div class="wager-builder__quick">
              <button
                v-for="amount in quickWagerOptions"
                :key="amount"
                type="button"
                class="wager-chip"
                :class="{ 'wager-chip--active': wagerAmount === amount }"
                :disabled="actionLocked"
                @click="setWagerAmount(amount)"
              >
                {{ formatWagerOption(amount) }}
              </button>
              <button
                v-if="false"
                type="button"
                class="wager-chip"
                :class="{ 'wager-chip--active': wagerAmount === maxWagerAmount }"
                :disabled="actionLocked"
                @click="setWagerAmount(maxWagerAmount)"
              >
                全部 {{ maxWagerAmount }}
              </button>
            </div>

            <label for="wager" class="wager-box">
              <span>{{ wagerAmountLabel }}</span>
              <input
                id="wager"
                :value="wagerAmount"
                type="number"
                :min="minWagerAmount || 1"
                :max="maxWagerAmount || undefined"
                class="wager-input"
                :disabled="actionLocked"
                @input="handleWagerInput"
              />
            </label>
            <p v-if="hasOpenBet" class="wager-builder__hint">
              需跟注 {{ callAmount }}，最小加注 {{ minWagerAmount }}，将加注到 {{ wagerTargetAmount }}
            </p>

            <div class="wager-keypad" aria-label="筹码软键盘">
              <button
                v-for="key in keypadKeys"
                :key="key"
                type="button"
                class="wager-key"
                :disabled="actionLocked"
                @click="pressWagerKey(key)"
              >
                {{ key }}
              </button>
              <button type="button" class="wager-key wager-key--utility" :disabled="actionLocked" @click="backspaceWagerAmount">退格</button>
              <button type="button" class="wager-key wager-key--utility" :disabled="actionLocked" @click="clearWagerAmount">清空</button>
            </div>
          </div>
          <p v-if="errorMessage" class="feedback-banner error">{{ errorMessage }}</p>
        </div>

        <div v-if="showSettlement && !showBattleSettlement" class="settlement-bottom">
          <BaseButton :variant="mySettlementPlayer?.is_ready ? 'success' : 'primary'" :loading="preparingNextHand && !mySettlementPlayer?.is_ready" :disabled="mySettlementPlayer?.is_ready" @click="prepareNextHand">
            {{ mySettlementPlayer?.is_ready ? '已准备' : '准备' }}
          </BaseButton>
          <BaseButton variant="secondary" @click="backToRoom">回到房间</BaseButton>
        </div>
      </section>

      <!-- RIGHT: Player list sidebar -->
      <aside class="player-sidebar surface-panel">
        <div class="player-sidebar__head">
          <span class="section-eyebrow">牌桌玩家</span>
        </div>
        <div class="player-sidebar__list">
          <article
            v-for="player in gameState?.players || []"
            :key="player.seat_no"
            class="player-card"
            :class="{
              'player-card--active': player.seat_no === gameState?.action_seat_no && !showSettlement,
              'player-card--thinking': player.seat_no === thinkingSeatNo,
              'player-card--me': player.seat_no === gameState?.my_seat_no,
              'player-card--folded': player.is_folded,
              'player-card--winner': player.is_winner,
            }"
          >
            <div class="player-card__row">
              <div class="player-card__avatar">
                <BaseAvatar
                  :name="player.display_name"
                  :src="playerAvatarSrc(player)"
                  :size="player.seat_no === gameState?.action_seat_no && !showSettlement ? 'md' : 'sm'"
                />
                <span v-if="player.seat_no === thinkingSeatNo" class="player-card__dots" aria-hidden="true">
                  <span></span><span></span><span></span>
                </span>
              </div>
              <div class="player-card__main">
                <span class="player-card__name">
                  {{ player.display_name }}
                  <span v-if="player.is_ai" class="player-card__ai">AI</span>
                  <span v-if="player.is_owner" class="player-card__owner">房主</span>
                  <span v-if="player.seat_no === gameState?.my_seat_no" class="player-card__self">你</span>
                </span>
                <span class="player-card__stack">{{ player.stack }}</span>
                <span class="player-card__seat">
                  座位 {{ player.seat_no + 1 }}
                  <template v-for="badge in positionBadgesForPlayer(player)" :key="`${player.seat_no}-${badge}`">
                    <b>{{ badge }}</b>
                  </template>
                </span>
              </div>
              <div class="player-card__right">
                <span v-if="player.current_bet > 0" class="player-card__bet">+{{ player.current_bet }}</span>
                <span v-if="showSettlement" class="player-card__ready" :class="{ 'player-card__ready--on': player.is_ready }">
                  {{ player.is_ready ? '准备' : '未准备' }}
                </span>
              </div>
            </div>
            <div v-if="player.seat_no === gameState?.action_seat_no && !showSettlement" class="player-card__decision">
              <span>{{ activeDecisionText(player) }}</span>
              <strong>{{ countdownSeconds }}s</strong>
            </div>
            <div v-if="playerActions.get(player.seat_no)" class="player-card__action-row">
              <span class="player-card__action-pill" :class="`player-card__action-pill--${playerActions.get(player.seat_no)!.variant}`">
                {{ playerActions.get(player.seat_no)!.shortLabel }}
                <span v-if="playerActions.get(player.seat_no)!.amount > 0" class="player-card__action-amount">{{ playerActions.get(player.seat_no)!.amount }}</span>
              </span>
            </div>

            <div v-if="player.seat_no === gameState?.action_seat_no && !showSettlement" class="turn-meter">
              <div class="turn-meter__bar" :style="{ transform: `scaleX(${countdownProgress})` }"></div>
            </div>

            <div v-if="showSettlement" class="player-card__showdown">
              <div v-if="cardsForPlayer(player).length" class="card-row card-row--compact">
                <div
                  v-for="card in cardsForPlayer(player)"
                  :key="`${player.seat_no}-${card.key}`"
                  class="poker-card poker-card--mini"
                  :class="{ 'poker-card--red': card.red }"
                >
                  <span class="poker-card__rank">{{ card.rank }}</span>
                  <span class="poker-card__suit">{{ card.suit }}</span>
                </div>
              </div>
              <span v-if="player.hand_rank_name" class="player-card__hand-name">{{ player.hand_rank_name }}</span>
              <span v-if="player.profit_amount !== 0" class="player-card__profit" :class="player.profit_amount > 0 ? 'player-card__profit--win' : 'player-card__profit--lose'">
                {{ player.profit_amount > 0 ? '+' : '' }}{{ player.profit_amount }}
              </span>
            </div>
          </article>
        </div>
      </aside>
    </div>

    <div v-if="showSettlement" class="settlement-modal" role="dialog" aria-modal="true" aria-labelledby="hand-settlement-title">
      <section class="settlement-modal__card" :class="{ 'settlement-modal__card--battle': showBattleSettlement }">
        <div class="settlement-modal__head">
          <p class="section-eyebrow">{{ showBattleSettlement ? '对战结算' : '本轮结算' }}</p>
          <h2 id="hand-settlement-title">{{ settlementTitle }}</h2>
          <p>{{ settlementSubtitle }}</p>
        </div>

        <div class="settlement-modal__board">
          <span>牌河</span>
          <div class="card-row card-row--compact">
            <div
              v-for="card in communityCards.filter((item) => !item.hidden)"
              :key="`board-${card.key}`"
              class="poker-card poker-card--mini"
              :class="{ 'poker-card--red': card.red }"
            >
              <span class="poker-card__rank">{{ card.rank }}</span>
              <span class="poker-card__suit">{{ card.suit }}</span>
            </div>
          </div>
        </div>

        <div class="settlement-modal__players">
          <article
            v-for="(player, index) in settlementPlayers"
            :key="`settlement-${player.seat_no}`"
            class="settlement-modal__player"
            :class="{ 'settlement-modal__player--winner': player.is_winner }"
          >
            <div class="settlement-modal__identity">
              <strong><span v-if="showBattleSettlement" class="settlement-modal__rank">#{{ index + 1 }}</span>{{ player.display_name }}</strong>
              <small>{{ player.hand_rank_name || (player.is_winner ? '弃牌获胜' : '未摊牌') }}</small>
            </div>
            <div class="settlement-modal__hand card-row card-row--compact">
              <div
                v-for="card in cardsForPlayer(player)"
                :key="`modal-${player.seat_no}-${card.key}`"
                class="poker-card poker-card--mini"
                :class="{ 'poker-card--red': card.red }"
              >
                <span class="poker-card__rank">{{ card.rank }}</span>
                <span class="poker-card__suit">{{ card.suit }}</span>
              </div>
              <span v-if="!cardsForPlayer(player).length" class="settlement-modal__no-cards">无手牌</span>
            </div>
            <div class="settlement-modal__numbers">
              <span>{{ player.stack }}</span>
              <span :class="player.profit_amount >= 0 ? 'profit-win' : 'profit-loss'">
                {{ player.profit_amount >= 0 ? '+' : '' }}{{ player.profit_amount }}
              </span>
              <small>{{ showBattleSettlement ? '最终分数' : (player.is_ready ? '已准备' : '等待准备') }}</small>
            </div>
          </article>
        </div>

        <div class="settlement-modal__actions">
          <BaseButton v-if="showBattleSettlement" :loading="preparingNextHand" @click="confirmBattleSettlement">
            确认并回到房间
          </BaseButton>
          <BaseButton v-else :variant="mySettlementPlayer?.is_ready ? 'success' : 'primary'" :loading="preparingNextHand && !mySettlementPlayer?.is_ready" :disabled="mySettlementPlayer?.is_ready" @click="prepareNextHand">
            {{ mySettlementPlayer?.is_ready ? '已准备' : '准备' }}
          </BaseButton>
          <BaseButton v-if="!showBattleSettlement" variant="secondary" @click="backToRoom">回到房间</BaseButton>
        </div>
      </section>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import BaseAvatar from '@/components/BaseAvatar.vue'
import BaseButton from '@/components/BaseButton.vue'
import request from '@/api/request'
import { getAIAvatarSrc, getAIPortraitSrc } from '@/utils/aiAssets'
import ws from '@/api/websocket'

type GamePlayer = {
  seat_no: number
  display_name: string
  avatar_url?: string | null
  is_ai: boolean
  is_owner: boolean
  is_ready: boolean
  hole_cards?: string[] | null
  showdown_cards?: string[] | null
  stack: number
  current_bet: number
  is_folded: boolean
  is_all_in: boolean
  is_active: boolean
  hand_rank_name?: string | null
  result?: string | null
  profit_amount: number
  is_winner: boolean
}

type GameState = {
  id: number
  room_id: number
  phase: string
  status: string
  dealer_seat_no?: number | null
  small_blind_seat_no?: number | null
  big_blind_seat_no?: number | null
  small_blind?: number | null
  big_blind?: number | null
  board_cards: string[]
  pot_amount: number
  current_bet_amount: number
  action_seat_no: number | null
  my_seat_no: number | null
  my_cards: string[] | null
  winner_seat_nos: number[]
  winning_hand_name?: string | null
  battle_ended?: boolean
  battle_end_reason?: string | null
  players: GamePlayer[]
}

type LastActionVariant = 'check' | 'call' | 'bet' | 'raise' | 'all_in' | 'fold'
type WagerIntensity = 'normal' | 'special-100' | 'special-300' | 'special-500'

type LastAction = {
  seatNo: number
  displayName: string
  label: string
  shortLabel: string
  variant: LastActionVariant
  intensity: WagerIntensity
  isAi: boolean
  amount: number
}

const AI_THINKING_MS = 900
const PLAYER_TURN_MS = 15000

const route = useRoute()
const router = useRouter()

const gameState = ref<GameState | null>(null)
const loading = ref(false)
const submitting = ref(false)
const preparingNextHand = ref(false)
const autoActing = ref(false)
const aiThinking = ref(false)
const thinkingSeatNo = ref<number | null>(null)
const errorMessage = ref('')
const wagerAmount = ref(20)
const aiThinkingTimer = ref<number | null>(null)
const aiStepActive = ref(false)
const aiStepGeneration = ref(0)
const lastAction = ref<LastAction | null>(null)
const playerActions = ref<Map<number, LastAction>>(new Map())
const chipActionFx = ref<LastAction | null>(null)
const chipActionTimer = ref<number | null>(null)
const boardRevealKeys = ref<Set<string>>(new Set())
const boardRevealTimer = ref<number | null>(null)
const roomSnapshotPlayers = ref<any[]>([])
const turnDeadlineTs = ref<number | null>(null)
const nowTs = ref(Date.now())
const turnTicker = ref<number | null>(null)
const nextHandPollTimer = ref<number | null>(null)
const settlementRoomPollTimer = ref<number | null>(null)
const activeGameSyncTimer = ref<number | null>(null)

const gameId = computed(() => {
  const parsed = Number(route.params.gameId)
  return Number.isInteger(parsed) && parsed > 0 ? parsed : null
})
const currentRoomId = computed(() => {
  const roomId = gameState.value?.room_id
  return typeof roomId === 'number' && Number.isInteger(roomId) && roomId > 0 ? roomId : null
})
const myCards = computed(() => gameState.value?.my_cards || [])
const myCurrentBet = computed(() => {
  const mySeat = gameState.value?.my_seat_no
  if (mySeat === null || mySeat === undefined) return 0
  return gameState.value?.players.find((player) => player.seat_no === mySeat)?.current_bet || 0
})
const toCallAmount = computed(() => Math.max(0, (gameState.value?.current_bet_amount || 0) - myCurrentBet.value))
const hasOpenBet = computed(() => (gameState.value?.current_bet_amount || 0) > 0)
const wagerAction = computed(() => (hasOpenBet.value ? 'raise' : 'bet'))
const wagerActionLabel = computed(() => (hasOpenBet.value ? '加注' : '下注'))
const wagerAmountLabel = computed(() => (hasOpenBet.value ? '加注额' : wagerActionLabel.value))
const isMyTurn = computed(() => gameState.value?.action_seat_no === gameState.value?.my_seat_no && !showSettlement.value)
const canCheck = computed(() => toCallAmount.value === 0)
const canCall = computed(() => toCallAmount.value > 0)
const callAmount = computed(() => toCallAmount.value)
const myActingPlayer = computed(() => {
  const mySeat = gameState.value?.my_seat_no
  if (mySeat === null || mySeat === undefined) return null
  return gameState.value?.players.find((player) => player.seat_no === mySeat) || null
})
const myStack = computed(() => Math.max(0, myActingPlayer.value?.stack || 0))
const maxWagerAmount = computed(() => {
  if (wagerAction.value === 'raise') {
    return Math.max(0, myStack.value - toCallAmount.value)
  }
  return myStack.value
})
const minWagerAmount = computed(() => {
  const max = maxWagerAmount.value
  if (max <= 0) return 0
  const blind = Math.max(1, gameState.value?.big_blind || 1)
  if (wagerAction.value === 'raise') {
    return Math.max(blind, gameState.value?.current_bet_amount || blind)
  }
  return Math.min(max, blind)
})
const wagerTargetAmount = computed(() => {
  if (wagerAction.value === 'raise') {
    return (gameState.value?.current_bet_amount || 0) + wagerAmount.value
  }
  return wagerAmount.value
})
const wagerButtonText = computed(() => (
  wagerAction.value === 'raise'
    ? `加注到 ${wagerTargetAmount.value}`
    : `${wagerActionLabel.value} ${wagerAmount.value}`
))
const quickWagerOptions = computed(() => {
  const min = minWagerAmount.value
  const max = maxWagerAmount.value
  if (max <= 0 || max < min) return []
  const pot = Math.max(0, gameState.value?.pot_amount || 0)
  const common = wagerAction.value === 'raise'
    ? [min, Math.ceil(pot * 0.5), pot, max]
    : [min, 50, 100, 200, 400, max]
  return Array.from(new Set(common.map((amount) => clampWagerAmount(amount)))).filter((amount) => amount > 0)
})
const keypadKeys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '0', '00']
const actionLocked = computed(() => !isMyTurn.value || submitting.value || aiThinking.value || showSettlement.value || autoActing.value)
const showSettlement = computed(() => gameState.value?.phase === 'settled' || gameState.value?.status === 'finished')
const showBattleSettlement = computed(() => Boolean(gameState.value?.battle_ended))
const nextHandPlayers = computed(() => roomSnapshotPlayers.value.length > 0 ? roomSnapshotPlayers.value : (gameState.value?.players || []))
const settlementPlayers = computed(() => [...(gameState.value?.players || [])].sort((a, b) => {
  if (showBattleSettlement.value && b.stack !== a.stack) return b.stack - a.stack
  if (Number(b.is_winner) !== Number(a.is_winner)) return Number(b.is_winner) - Number(a.is_winner)
  return (b.profit_amount || 0) - (a.profit_amount || 0)
}))
const mySettlementPlayer = computed(() => {
  const mySeat = gameState.value?.my_seat_no
  if (mySeat === null || mySeat === undefined) return null
  return gameState.value?.players.find((player) => player.seat_no === mySeat) || null
})
const isRoomOwner = computed(() => Boolean(mySettlementPlayer.value?.is_owner))
const canStartNextGame = computed(() => (
  showSettlement.value
  && isRoomOwner.value
  && nextHandPlayers.value.length >= 2
  && nextHandPlayers.value.every((player) => player.is_ai || player.is_ready)
))
const actingPlayer = computed(() => gameState.value?.players.find((player) => player.seat_no === gameState.value?.action_seat_no) || null)
const countdownMs = computed(() => Math.max(0, (turnDeadlineTs.value || 0) - nowTs.value))
const countdownSeconds = computed(() => Math.ceil(countdownMs.value / 1000))
const countdownProgress = computed(() => turnDeadlineTs.value ? Math.max(0, Math.min(1, countdownMs.value / PLAYER_TURN_MS)) : 0)
const countdownLabel = computed(() => turnDeadlineTs.value ? `${countdownSeconds.value}s` : '--')
const mySeatLabel = computed(() => {
  const seatNo = gameState.value?.my_seat_no
  if (seatNo === null || seatNo === undefined) return ''
  const badges = positionBadgesForSeat(seatNo)
  return badges.length ? `座位 ${seatNo + 1} · ${badges.join('/')}` : `座位 ${seatNo + 1}`
})
const spotlightPlayer = computed(() => {
  if (thinkingSeatNo.value !== null) {
    return gameState.value?.players.find((player) => player.seat_no === thinkingSeatNo.value && player.is_ai) || null
  }
  if (actingPlayer.value?.is_ai) return actingPlayer.value
  if (lastAction.value?.isAi) {
    return gameState.value?.players.find((player) => player.seat_no === lastAction.value?.seatNo) || null
  }
  return null
})
const spotlightPortraitSrc = computed(() => spotlightPlayer.value ? getAIPortraitSrc(spotlightPlayer.value.display_name, spotlightPlayer.value.is_ai) : null)
const spotlightText = computed(() => {
  if (thinkingSeatNo.value !== null && spotlightPlayer.value) return `${spotlightPlayer.value.display_name} 正在观察牌桌并评估下注。`
  if (lastAction.value?.isAi && spotlightPlayer.value) return `${spotlightPlayer.value.display_name}刚刚${lastAction.value.label}。`
  if (spotlightPlayer.value) return `${spotlightPlayer.value.display_name} 当前是桌面焦点角色。`
  return ''
})
const phaseText = computed(() => {
  switch (gameState.value?.phase) {
    case 'flop':
      return '翻牌圈'
    case 'turn':
      return '转牌圈'
    case 'river':
      return '河牌圈'
    case 'settled':
      return '摊牌结算'
    default:
      return '翻前'
  }
})
const turnLabel = computed(() => {
  if (showSettlement.value) return '本手已结算'
  if (thinkingSeatNo.value !== null) {
    const thinkingPlayer = gameState.value?.players.find((player) => player.seat_no === thinkingSeatNo.value)
    if (thinkingPlayer) return `${thinkingPlayer.display_name} 正在思考`
  }
  if (isMyTurn.value) return '现在轮到你'
  if (actingPlayer.value) return `${actingPlayer.value.display_name} 正在行动`
  return '等待下一步操作'
})
const autoActionText = computed(() => {
  if (showSettlement.value) return ''
  if (!turnDeadlineTs.value) return '等待轮到当前行动位。'
  if (isMyTurn.value) {
    return `超时后将自动${canCheck.value ? '过牌' : '弃牌'}。`
  }
  return '当前行动位正在倒计时。'
})
const actionHint = computed(() => {
  if (showBattleSettlement.value) return '对战已经结束，确认结算后会回到房间等待状态。'
  if (showSettlement.value) return '牌面已经摊开，准备后等待房主开局。'
  if (aiThinking.value) return 'AI 回合停留展示中，动作完成后会直接更新到桌面。'
  if (lastAction.value) return `${lastAction.value.displayName}${lastAction.value.label}`
  if (isMyTurn.value) return canCheck.value ? '你可以过牌、下注或直接全下。' : `你需要跟注 ${callAmount.value} 才能继续。`
  return '等待当前行动玩家完成操作。'
})
const settlementTitle = computed(() => {
  if (showBattleSettlement.value) {
    const leader = settlementPlayers.value[0]
    return leader ? `${leader.display_name} 登顶` : '对战已结算'
  }
  const winners = (gameState.value?.players || []).filter((player) => player.is_winner)
  if (winners.length === 1) return `${winners[0].display_name} 获胜`
  if (winners.length > 1) return '平分底池'
  return '本手已结算'
})
const settlementSubtitle = computed(() => {
  if (showBattleSettlement.value) return gameState.value?.battle_end_reason || '按最终分数从高到低排名。'
  if (gameState.value?.winning_hand_name) return `制胜牌型：${gameState.value.winning_hand_name}`
  return '所有可展示牌面已经直接展开在牌桌上。'
})
const communityCards = computed(() => {
  const cards = gameState.value?.board_cards || []
  return Array.from({ length: 5 }, (_, index) => ({
    key: `${index}-${cards[index] || 'hidden'}`,
    ...formatCard(cards[index]),
    hidden: !cards[index],
    justRevealed: Boolean(cards[index] && boardRevealKeys.value.has(`${index}-${cards[index]}`)),
  }))
})
const playerHandCards = computed(() => myCards.value.map((card, index) => ({
  key: `${index}-${card}`,
  ...formatCard(card),
})))

onMounted(async () => {
  if (gameId.value === null) {
    router.replace('/lobby')
    return
  }
  await loadCurrentGame()
  startTurnTicker()
})

onUnmounted(() => {
  teardownRealtime()
  clearAiThinkingTimer()
  clearChipActionTimer()
  clearBoardRevealTimer()
  clearNextHandPollTimer()
  clearSettlementRoomPollTimer()
  stopActiveGameSync()
  stopTurnTicker()
  aiStepActive.value = false
  aiStepGeneration.value++ // Invalidate any pending AI step
})

watch(gameId, async (nextGameId, previousGameId) => {
  if (nextGameId === null) {
    router.replace('/lobby')
    return
  }
  if (!previousGameId || nextGameId === previousGameId) return
  await loadCurrentGame()
})

async function loadCurrentGame() {
  teardownRealtime()
  resetHandRuntimeState()
  await refreshGame()
  resetWagerAmount()
  setupRealtime()
  startActiveGameSync()
}

function resetHandRuntimeState() {
  clearAiThinkingTimer()
  clearChipActionTimer()
  clearNextHandPollTimer()
  clearSettlementRoomPollTimer()
  stopActiveGameSync()
  submitting.value = false
  preparingNextHand.value = false
  autoActing.value = false
  aiThinking.value = false
  thinkingSeatNo.value = null
  aiStepActive.value = false
  aiStepGeneration.value++
  lastAction.value = null
  playerActions.value = new Map()
  chipActionFx.value = null
  boardRevealKeys.value = new Set()
  roomSnapshotPlayers.value = []
  turnDeadlineTs.value = null
  errorMessage.value = ''
}

async function refreshGame() {
  if (gameId.value === null) {
    router.replace('/lobby')
    return
  }
  loading.value = true
  errorMessage.value = ''

  try {
    applyIncomingState(await request.get(`/games/${gameId.value}`), false)
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '加载牌局失败。'
    } else {
      errorMessage.value = '加载牌局失败。'
    }
  } finally {
    loading.value = false
  }
}

function setupRealtime() {
  const token = localStorage.getItem('access_token')
  const roomId = gameState.value?.room_id
  if (!roomId) return

  ws.on('game_state', handleGameState)
  ws.on('your_turn', handleGameState)
  ws.on('room_update', handleRoomUpdate)
  ws.on('room_closed', handleRoomClosed)

  ws.connect(roomId, token || undefined)
    .then(() => {
      registerCurrentSeat()
    })
    .catch(() => {
      // Keep REST flow usable even if websocket handshake fails.
    })
}

function teardownRealtime() {
  ws.off('game_state', handleGameState)
  ws.off('your_turn', handleGameState)
  ws.off('room_update', handleRoomUpdate)
  ws.off('room_closed', handleRoomClosed)
  ws.disconnect()
}

function handleGameState(data: GameState) {
  applyIncomingState(data, true)
}

function handleRoomUpdate(snapshot: any) {
  if (!snapshot || snapshot.id !== gameState.value?.room_id) return
  if (snapshot.status === 'closed') {
    returnToLobbyAfterRoomClosed()
    return
  }
  mergeRoomSnapshotIntoGameState(snapshot)
  if (snapshot.status === 'playing' && snapshot.current_game_id && snapshot.current_game_id !== gameState.value?.id) {
    clearNextHandPollTimer()
    preparingNextHand.value = false
    router.push(`/games/${snapshot.current_game_id}`)
  }
}

function mergeRoomSnapshotIntoGameState(snapshot: any) {
  if (!gameState.value || !Array.isArray(snapshot.players)) return

  roomSnapshotPlayers.value = snapshot.players
  const playersBySeat = new Map(snapshot.players.map((player: any) => [player.seat_no, player]))
  gameState.value = {
    ...gameState.value,
    players: gameState.value.players.map((player) => {
      const roomPlayer: any = playersBySeat.get(player.seat_no)
      if (!roomPlayer) return player

      return {
        ...player,
        display_name: roomPlayer.display_name ?? player.display_name,
        avatar_url: roomPlayer.avatar_url ?? player.avatar_url,
        is_owner: Boolean(roomPlayer.is_owner),
        is_ready: Boolean(roomPlayer.is_ready),
        stack: typeof roomPlayer.current_stack === 'number' ? roomPlayer.current_stack : player.stack,
      }
    }),
  }
}

function handleRoomClosed(payload: any) {
  if (!payload || payload.room_id !== gameState.value?.room_id) return
  returnToLobbyAfterRoomClosed()
}

function returnToLobbyAfterRoomClosed() {
  clearSettlementRoomPollTimer()
  clearNextHandPollTimer()
  stopActiveGameSync()
  teardownRealtime()
  preparingNextHand.value = false
  router.replace('/lobby')
}

function registerCurrentSeat() {
  const seatNo = gameState.value?.my_seat_no
  if (seatNo === null || seatNo === undefined || !ws.isConnected) return
  ws.send('join', { seat_no: seatNo })
}

function applyIncomingState(data: GameState, _withAIPause: boolean) {
  clearAiThinkingTimer()
  aiStepActive.value = false

  const previousState = gameState.value
  const nextState: GameState = {
    ...data,
    my_seat_no: data.my_seat_no ?? previousState?.my_seat_no ?? null,
    my_cards: data.my_cards ?? previousState?.my_cards ?? null,
  }

  const inferredAction = inferLastAction(previousState, nextState)
  if (inferredAction) {
    lastAction.value = inferredAction
    playerActions.value.set(inferredAction.seatNo, inferredAction)
    chipActionFx.value = inferredAction.amount > 0 ? inferredAction : null
    if (chipActionFx.value) {
      resetChipActionTimer()
    }
  }

  aiThinking.value = false
  thinkingSeatNo.value = null
  commitState(nextState, previousState)
}

function commitState(nextState: GameState, previousState: GameState | null) {
  // Clear per-player actions when phase changes (new street = fresh round of actions)
  if (previousState && previousState.phase !== nextState.phase && nextState.phase !== 'settled') {
    playerActions.value = new Map()
  }
  const previousWagerAmount = wagerAmount.value
  const shouldResetWager = shouldResetWagerAmount(previousState, nextState)
  markRevealedBoardCards(previousState, nextState)
  gameState.value = nextState
  if (shouldResetWager) {
    resetWagerAmount()
  } else {
    wagerAmount.value = clampWagerAmount(previousWagerAmount)
  }
  updateTurnDeadline(previousState, nextState)
  registerCurrentSeat()
  updateSettlementRoomPolling()
  updateActiveGameSync()
  startAiStepIfNeeded()
}

function clearAiThinkingTimer() {
  if (aiThinkingTimer.value !== null) {
    window.clearTimeout(aiThinkingTimer.value)
    aiThinkingTimer.value = null
  }
}

function clearNextHandPollTimer() {
  if (nextHandPollTimer.value !== null) {
    window.clearInterval(nextHandPollTimer.value)
    nextHandPollTimer.value = null
  }
}

function clearSettlementRoomPollTimer() {
  if (settlementRoomPollTimer.value !== null) {
    window.clearInterval(settlementRoomPollTimer.value)
    settlementRoomPollTimer.value = null
  }
}

function startActiveGameSync() {
  stopActiveGameSync()
  updateActiveGameSync()
}

function stopActiveGameSync() {
  if (activeGameSyncTimer.value !== null) {
    window.clearInterval(activeGameSyncTimer.value)
    activeGameSyncTimer.value = null
  }
}

function updateActiveGameSync() {
  if (!gameState.value || showSettlement.value) {
    stopActiveGameSync()
    return
  }
  if (activeGameSyncTimer.value !== null) return

  activeGameSyncTimer.value = window.setInterval(async () => {
    if (!gameState.value || showSettlement.value || loading.value || submitting.value || aiThinking.value || aiStepActive.value) return
    try {
      const state = await request.get(`/games/${gameId.value}`)
      applyIncomingState(state, false)
    } catch {
      // WebSocket remains the primary realtime path; polling is only reconciliation.
    }
  }, 1800)
}

function updateSettlementRoomPolling() {
  if (!showSettlement.value || !gameState.value?.room_id) {
    clearSettlementRoomPollTimer()
    return
  }
  if (settlementRoomPollTimer.value !== null) return

  void syncSettlementRoomState()
  settlementRoomPollTimer.value = window.setInterval(() => {
    void syncSettlementRoomState()
  }, 1200)
}

async function syncSettlementRoomState() {
  if (currentRoomId.value === null) return
  const currentGame = gameState.value
  if (!currentGame) return
  try {
    const room = await request.get(`/rooms/${currentRoomId.value}`)
    if (room.status === 'closed') {
      returnToLobbyAfterRoomClosed()
      return
    }
    mergeRoomSnapshotIntoGameState(room)
    if (room.status === 'playing' && room.current_game_id && room.current_game_id !== currentGame.id) {
      clearSettlementRoomPollTimer()
      clearNextHandPollTimer()
      preparingNextHand.value = false
      router.push(`/games/${room.current_game_id}`)
    }
  } catch (error) {
    if (isClosedRoomError(error)) {
      returnToLobbyAfterRoomClosed()
    }
  }
}

/**
 * AI stepping loop: when the next actor is AI, show "thinking" for 3 seconds,
 * then call GET to resolve ONE AI action, and repeat if still AI.
 */
function startAiStepIfNeeded() {
  if (showSettlement.value || !gameState.value || aiStepActive.value || gameId.value === null) return

  const actorSeat = gameState.value.action_seat_no
  if (actorSeat === null) return

  const actor = gameState.value.players.find((p) => p.seat_no === actorSeat)
  if (!actor || !actor.is_ai) {
    aiThinking.value = false
    thinkingSeatNo.value = null
    return
  }

  // AI is acting — start stepping
  aiThinking.value = true
  thinkingSeatNo.value = actorSeat
  aiStepActive.value = true
  const gen = ++aiStepGeneration.value

  clearAiThinkingTimer()
  aiThinkingTimer.value = window.setTimeout(async () => {
    aiThinkingTimer.value = null
    if (aiStepGeneration.value !== gen) return // Stale, skip

    try {
      const data = await request.post(`/games/${gameId.value}/ai-step`)
      if (aiStepGeneration.value !== gen) return // Stale after fetch

      const previousState = gameState.value
      const nextState: GameState = {
        ...data,
        my_seat_no: data.my_seat_no ?? previousState?.my_seat_no ?? null,
        my_cards: data.my_cards ?? previousState?.my_cards ?? null,
      }

      // Infer the AI action for the notification banner
      const inferredAction = inferLastAction(previousState, nextState)
      if (inferredAction) {
        lastAction.value = inferredAction
        playerActions.value.set(inferredAction.seatNo, inferredAction)
        chipActionFx.value = inferredAction.amount > 0 ? inferredAction : null
        if (chipActionFx.value) {
          resetChipActionTimer()
        }
	      }

	      aiThinking.value = false
	      thinkingSeatNo.value = null
	      aiStepActive.value = false
	      commitState(nextState, previousState)
    } catch (e) {
      aiThinking.value = false
      thinkingSeatNo.value = null
      aiStepActive.value = false
      if (axios.isAxiosError(e) && e.response?.status === 404 && gameState.value?.room_id) {
        try {
          if (currentRoomId.value === null) {
            router.replace('/lobby')
            return
          }
          const room = await request.get(`/rooms/${currentRoomId.value}`)
          if (room.current_game_id) {
            if (room.current_game_id !== gameId.value) {
              router.replace(`/games/${room.current_game_id}`)
            } else {
              await refreshGame()
            }
          } else {
            router.replace(`/rooms/${currentRoomId.value}`)
          }
        } catch {
          router.replace('/lobby')
        }
      }
    }
  }, AI_THINKING_MS)
}

function updateTurnDeadline(previousState: GameState | null, nextState: GameState) {
  if (showSettlementFrom(nextState) || nextState.action_seat_no === null) {
    turnDeadlineTs.value = null
    autoActing.value = false
    return
  }

  const seatChanged = previousState?.action_seat_no !== nextState.action_seat_no
  const phaseChanged = previousState?.phase !== nextState.phase
  if (!turnDeadlineTs.value || seatChanged || phaseChanged) {
    turnDeadlineTs.value = Date.now() + PLAYER_TURN_MS
    autoActing.value = false
  }
}

function startTurnTicker() {
  stopTurnTicker()
  turnTicker.value = window.setInterval(() => {
    nowTs.value = Date.now()
    if (turnDeadlineTs.value && nowTs.value >= turnDeadlineTs.value && isMyTurn.value && !submitting.value && !autoActing.value) {
      autoActing.value = true
      const autoAction = canCheck.value ? 'check' : 'fold'
      void submitAction(autoAction)
    }
  }, 150)
}

function stopTurnTicker() {
  if (turnTicker.value !== null) {
    window.clearInterval(turnTicker.value)
    turnTicker.value = null
  }
}

function resetChipActionTimer() {
  clearChipActionTimer()
  chipActionTimer.value = window.setTimeout(() => {
    chipActionFx.value = null
  }, 1500)
}

function clearChipActionTimer() {
  if (chipActionTimer.value !== null) {
    window.clearTimeout(chipActionTimer.value)
    chipActionTimer.value = null
  }
}

function markRevealedBoardCards(previousState: GameState | null, nextState: GameState) {
  const previousCards = previousState?.board_cards || []
  const nextCards = nextState.board_cards || []
  const revealed = nextCards
    .map((card, index) => (card && previousCards[index] !== card ? `${index}-${card}` : null))
    .filter((key): key is string => Boolean(key))

  if (!previousState || revealed.length === 0) return

  boardRevealKeys.value = new Set(revealed)
  clearBoardRevealTimer()
  boardRevealTimer.value = window.setTimeout(() => {
    boardRevealKeys.value = new Set()
    boardRevealTimer.value = null
  }, 900)
}

function clearBoardRevealTimer() {
  if (boardRevealTimer.value !== null) {
    window.clearTimeout(boardRevealTimer.value)
    boardRevealTimer.value = null
  }
}

function showSettlementFrom(state: GameState | null | undefined) {
  return state?.phase === 'settled' || state?.status === 'finished'
}

function formatCard(card?: string | null) {
  if (!card) {
    return { rank: '??', suit: '', red: false }
  }

  const suitCode = card.slice(-1).toLowerCase()
  const rankCode = card.slice(0, -1).toUpperCase()
  const suitMap: Record<string, string> = {
    s: '♠',
    h: '♥',
    d: '♦',
    c: '♣',
  }

  const rankDisplay: Record<string, string> = {
    T: '10',
  }

  return {
    rank: rankDisplay[rankCode] || rankCode,
    suit: suitMap[suitCode] || suitCode,
    red: suitCode === 'h' || suitCode === 'd',
  }
}

function cardsForPlayer(player: GamePlayer) {
  const codes = player.showdown_cards?.length ? player.showdown_cards : player.hole_cards || []
  return codes.map((card, index) => ({
    key: `${index}-${card}`,
    ...formatCard(card),
  }))
}

function inferLastAction(previousState: GameState | null, nextState: GameState): LastAction | null {
  if (!previousState) return null

  const actorSeat = previousState.action_seat_no
  if (actorSeat === null || actorSeat === undefined) return null

  const previousPlayer = previousState.players.find((player) => player.seat_no === actorSeat)
  const nextPlayer = nextState.players.find((player) => player.seat_no === actorSeat)
  if (!previousPlayer || !nextPlayer) return null

  const toCall = Math.max(0, previousState.current_bet_amount - previousPlayer.current_bet)
  const contribution = Math.max(0, previousPlayer.stack - nextPlayer.stack)
  let label = ''
  let shortLabel = ''
  let variant: LastActionVariant = 'check'
  let amount = contribution

  if (!previousPlayer.is_folded && nextPlayer.is_folded) {
    label = '弃牌'
    shortLabel = '弃牌'
    variant = 'fold'
    amount = 0
  } else if (nextPlayer.current_bet > previousPlayer.current_bet) {
    if (nextPlayer.is_all_in && nextPlayer.stack === 0) {
      label = `全下 ${contribution}`
      shortLabel = '全下'
      variant = 'all_in'
    } else if (previousState.current_bet_amount === 0) {
      label = `下注 ${contribution}`
      shortLabel = '下注'
      variant = 'bet'
    } else if (nextPlayer.current_bet > previousState.current_bet_amount) {
      label = `加注到 ${nextPlayer.current_bet}`
      shortLabel = '加注'
      variant = 'raise'
      amount = nextPlayer.current_bet
    } else if (contribution === toCall) {
      label = `跟注 ${contribution}`
      shortLabel = '跟注'
      variant = 'call'
    } else {
      label = `投入 ${contribution}`
      shortLabel = '下注'
      variant = 'bet'
    }
  } else if (previousState.current_bet_amount === previousPlayer.current_bet && nextPlayer.current_bet === previousPlayer.current_bet) {
    label = '过牌'
    shortLabel = '过牌'
    variant = 'check'
    amount = 0
  }

  if (!label) return null

  return {
    seatNo: actorSeat,
    displayName: nextPlayer.display_name,
    label,
    shortLabel,
      variant,
      intensity: wagerIntensity(amount),
      isAi: nextPlayer.is_ai,
      amount,
    }
  }

function wagerIntensity(amount: number): WagerIntensity {
  if (amount >= 500) return 'special-500'
  if (amount >= 300) return 'special-300'
  if (amount >= 100) return 'special-100'
  return 'normal'
}

function chipBurst(amount: number, variant: LastActionVariant) {
  const intensity = wagerIntensity(amount)
  const count = intensity === 'special-500'
    ? 12
    : intensity === 'special-300'
      ? 9
      : intensity === 'special-100'
        ? 7
        : Math.min(5, Math.max(2, Math.ceil(Math.log10(Math.max(10, amount)))))
  const offsets = variant === 'all_in'
    ? [-42, -30, -18, -6, 6, 18, 30, 42]
    : variant === 'raise'
      ? [-34, -22, -10, 10, 22, 34]
      : [-24, -12, 0, 12, 24]

  return Array.from({ length: count }, (_, index) => ({
    key: `${variant}-${intensity}-${amount}-${index}`,
    style: {
      '--chip-x': `${offsets[index % offsets.length]}px`,
      '--chip-y': `${-18 - (index % 4) * 9}px`,
      '--chip-tilt': `${(index % 2 === 0 ? 1 : -1) * (18 + index * 3)}deg`,
      '--chip-delay': `${index * (intensity === 'normal' ? 60 : 42)}ms`,
    },
  }))
}

function buildChipStack(stack: number) {
  const count = Math.min(7, Math.max(2, Math.ceil(Math.log10(Math.max(10, stack)))))
  const palette = stack >= 5000
    ? ['gold', 'gold', 'violet', 'crimson', 'onyx', 'gold', 'crimson']
    : stack >= 2000
      ? ['violet', 'emerald', 'gold', 'crimson', 'onyx', 'emerald', 'gold']
      : ['emerald', 'crimson', 'onyx', 'emerald', 'gold', 'crimson', 'onyx']

  return Array.from({ length: count }, (_, index) => ({
    key: `${stack}-${index}`,
    color: palette[index % palette.length],
    style: {
      transform: `translateY(${index * -5}px)`,
      zIndex: `${index + 1}`,
    },
  }))
}

function chipActionClass(player: GamePlayer) {
  if (!chipActionFx.value || chipActionFx.value.seatNo !== player.seat_no) return ''
  return `chip-stack__chip--anim-${chipActionFx.value.variant}`
}

function positionBadgesForSeat(seatNo: number) {
  const state = gameState.value
  if (!state) return []

  const badges: string[] = []
  if (state.dealer_seat_no === seatNo) badges.push('BTN')
  if (state.small_blind_seat_no === seatNo) badges.push('SB')
  if (state.big_blind_seat_no === seatNo) badges.push('BB')
  return badges
}

function positionBadgesForPlayer(player: GamePlayer) {
  return positionBadgesForSeat(player.seat_no)
}

function activeDecisionText(player: GamePlayer) {
  if (player.seat_no === gameState.value?.my_seat_no) {
    return toCallAmount.value > 0 ? `轮到你：跟注 ${toCallAmount.value} 或加注` : '轮到你：过牌或下注'
  }
  if (player.is_ai) return 'AI 正在思考'
  return '等待玩家决策'
}

function playerAvatarSrc(player: GamePlayer) {
  return player.avatar_url || getAIAvatarSrc(player.display_name, player.is_ai)
}

function playerPortraitSrc(player: GamePlayer) {
  return getAIPortraitSrc(player.display_name, player.is_ai)
}

function seatStyle(player: GamePlayer) {
  const portrait = playerPortraitSrc(player)
  if (!portrait) return undefined

  return {
    backgroundImage: `linear-gradient(90deg, color-mix(in oklab, var(--bg-canvas) 90%, black) 0%, color-mix(in oklab, var(--bg-canvas) 76%, black) 62%, transparent 100%), url("${portrait}")`,
    backgroundPosition: 'left top, right center',
    backgroundSize: 'auto, auto 108%',
    backgroundRepeat: 'no-repeat, no-repeat',
  }
}

async function submitAction(action: string, amount?: number) {
  if (!isMyTurn.value || gameId.value === null) return

  submitting.value = true
  errorMessage.value = ''

  try {
    const nextState = await request.post(`/games/${gameId.value}/action`, { action, amount })
    applyIncomingState(nextState, true)
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '提交动作失败。'
    } else {
      errorMessage.value = '提交动作失败。'
    }
  } finally {
    submitting.value = false
    autoActing.value = false
  }
}

async function submitWagerAction() {
  if (!isMyTurn.value) return
  const amount = clampWagerAmount(wagerAmount.value)
  if (amount <= 0 || amount < minWagerAmount.value) return
  wagerAmount.value = amount
  await submitAction(wagerAction.value, amount)
}

function clampWagerAmount(value: number) {
  const numeric = Number.isFinite(value) ? Math.floor(value) : 0
  const max = maxWagerAmount.value
  if (max <= 0) return 0
  return Math.min(max, Math.max(minWagerAmount.value || 1, numeric))
}

function shouldResetWagerAmount(previousState: GameState | null, nextState: GameState) {
  if (!previousState) return true
  if (nextState.phase === 'settled' || nextState.status === 'finished') return true
  if (nextState.action_seat_no !== nextState.my_seat_no) return true
  if (previousState.action_seat_no !== nextState.action_seat_no) return true
  if (previousState.phase !== nextState.phase) return true
  if ((previousState.current_bet_amount || 0) !== (nextState.current_bet_amount || 0)) return true
  return false
}

function resetWagerAmount() {
  const max = maxWagerAmount.value
  if (max <= 0) {
    wagerAmount.value = 0
    return
  }
  const preferred = quickWagerOptions.value[0] ?? Math.min(20, max)
  wagerAmount.value = clampWagerAmount(preferred)
}

function setWagerAmount(amount: number) {
  wagerAmount.value = clampWagerAmount(amount)
}

function formatWagerOption(amount: number) {
  if (amount === maxWagerAmount.value) return `全部 ${amount}`
  return wagerAction.value === 'raise' ? `+${amount}` : String(amount)
}

function handleWagerInput(event: Event) {
  const target = event.target as HTMLInputElement
  setWagerAmount(Number(target.value))
}

function pressWagerKey(key: string) {
  const current = String(Math.max(0, Math.floor(wagerAmount.value || 0)))
  const nextValue = current === '0' ? key : `${current}${key}`
  setWagerAmount(Number(nextValue))
}

function backspaceWagerAmount() {
  const current = String(Math.max(0, Math.floor(wagerAmount.value || 0)))
  const nextValue = current.length <= 1 ? 0 : Number(current.slice(0, -1))
  wagerAmount.value = nextValue > 0 ? clampWagerAmount(nextValue) : 0
}

function clearWagerAmount() {
  wagerAmount.value = 0
}

async function prepareNextHand() {
  if (currentRoomId.value === null) return
  const currentGame = gameState.value
  if (!currentGame) return

  preparingNextHand.value = true
  errorMessage.value = ''
  clearNextHandPollTimer()

  try {
    const currentRoom = await request.get(`/rooms/${currentRoomId.value}`)
    if (currentRoom.status === 'closed') {
      returnToLobbyAfterRoomClosed()
      return
    }
    if (currentRoom.status === 'playing' && currentRoom.current_game_id && currentRoom.current_game_id !== currentGame.id) {
      clearSettlementRoomPollTimer()
      router.push(`/games/${currentRoom.current_game_id}`)
      return
    }

    const readyResult = await request.post(`/rooms/${currentRoomId.value}/ready`, { ready: true, auto_start_when_ready: true })
    if (readyResult?.game_id) {
      clearSettlementRoomPollTimer()
      router.push(`/games/${readyResult.game_id}`)
      return
    }
    await syncSettlementRoomState()
    preparingNextHand.value = false
    const oldGameId = currentGame.id
    nextHandPollTimer.value = window.setInterval(async () => {
      try {
        if (currentRoomId.value === null) return
        const room = await request.get(`/rooms/${currentRoomId.value}`)
        if (room.status === 'closed') {
          returnToLobbyAfterRoomClosed()
          return
        }
        if (room.current_game_id && room.current_game_id !== oldGameId) {
          clearNextHandPollTimer()
          router.push(`/games/${room.current_game_id}`)
        }
      } catch (error) {
        if (isClosedRoomError(error)) {
          returnToLobbyAfterRoomClosed()
        }
      }
    }, 2000)
  } catch (error) {
    if (axios.isAxiosError(error)) {
      if (isClosedRoomError(error)) {
        returnToLobbyAfterRoomClosed()
        return
      }
      errorMessage.value = error.response?.data?.detail || '准备下一轮失败。'
    } else {
      errorMessage.value = '准备下一轮失败。'
    }
    preparingNextHand.value = false
  }
}

function isClosedRoomError(error: unknown) {
  if (!axios.isAxiosError(error)) return false
  const detail = String(error.response?.data?.detail || '')
  return error.response?.status === 404
    || detail === 'Room is closed'
    || detail === 'Room is already closed'
    || detail === 'Not in this room'
}

async function startNextGame() {
  if (currentRoomId.value === null || !canStartNextGame.value) return

  preparingNextHand.value = true
  errorMessage.value = ''
  clearNextHandPollTimer()

  try {
    const response = await request.post<{ game_id: number }>(`/rooms/${currentRoomId.value}/start`)
    clearNextHandPollTimer()
    router.push(`/games/${response.game_id}`)
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '开始新一轮失败。'
    } else {
      errorMessage.value = '开始新一轮失败。'
    }
  } finally {
    preparingNextHand.value = false
  }
}

async function endBattle() {
  if (currentRoomId.value === null || !isRoomOwner.value) return
  const confirmed = window.confirm('确定结束本次对战并立即结算吗？所有玩家会看到最终排名，然后回到房间等待。')
  if (!confirmed) return

  preparingNextHand.value = true
  errorMessage.value = ''

  try {
    const nextState = await request.post(`/rooms/${currentRoomId.value}/end-battle`)
    applyIncomingState(nextState, true)
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '结束对战失败。'
    } else {
      errorMessage.value = '结束对战失败。'
    }
  } finally {
    preparingNextHand.value = false
  }
}

async function confirmBattleSettlement() {
  if (currentRoomId.value === null) {
    router.push('/lobby')
    return
  }
  preparingNextHand.value = true
  clearSettlementRoomPollTimer()
  clearNextHandPollTimer()
  stopActiveGameSync()
  try {
    await request.post(`/rooms/${currentRoomId.value}/touch`)
  } catch {
    // Keep local navigation usable even if the keepalive request fails.
  }
  router.push(`/rooms/${currentRoomId.value}`)
}

async function leaveCurrentRoom() {
  if (currentRoomId.value === null) {
    router.push('/lobby')
    return
  }

  preparingNextHand.value = true
  errorMessage.value = ''

  try {
    const dissolve = await resolveLeaveMode()
    await request.post(`/rooms/${currentRoomId.value}/leave`, { dissolve })
    teardownRealtime()
    router.push('/lobby')
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '退出房间失败。'
    } else {
      errorMessage.value = '退出房间失败。'
    }
  } finally {
    preparingNextHand.value = false
  }
}

async function resolveLeaveMode() {
  if (!mySettlementPlayer.value?.is_owner) return false
  return window.confirm('你是房主。确定解散房间并让所有玩家回到大厅？取消则仅退出并转让房主。')
}

function backToRoom() {
  if (currentRoomId.value !== null) {
    void request.post(`/rooms/${currentRoomId.value}/touch`).catch(() => {
      // Keep local navigation usable even if the keepalive request fails.
    })
    router.push(`/rooms/${currentRoomId.value}`)
    return
  }
  router.push('/lobby')
}
</script>

<style lang="scss" scoped>

/* ─── Page Shell ─── */
.game-page {
  gap: var(--space-4);
}

/* ─── Header ─── */
.game-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-3) var(--space-5);
  border-bottom: 1px solid var(--border-subtle);
}

.game-header__left {
  display: flex;
  align-items: baseline;
  gap: var(--space-4);
}

.game-header__left .page-title {
  margin: 0;
}

.game-header__right {
  display: flex;
  gap: var(--space-2);
}

/* ─── Main Body: Table + Sidebar ─── */
.game-body {
  display: grid;
  grid-template-columns: 1fr 280px;
  gap: var(--space-4);
  min-height: 0;
  flex: 1;
}

/* ─── Game Table (Left Core) ─── */
.game-table {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-4);
  min-height: 0;
}

/* ─── Action Banner ─── */
.action-banner {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  min-height: 2.2rem;
  padding: 0.4rem 0.85rem;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-pill);
  background: color-mix(in oklab, var(--bg-canvas) 72%, black);
  color: var(--text-secondary);
  font-size: var(--text-sm);
}

.action-banner strong { color: var(--brand-gold); }

.action-banner--ai {
  background: color-mix(in oklab, var(--brand-gold) 12%, var(--bg-canvas));
  border-color: color-mix(in oklab, var(--brand-gold) 40%, transparent);
  animation: aiBannerGlow 1.5s ease-in-out infinite;
}

.ai-action-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.1rem 0.45rem;
  border-radius: var(--radius-pill);
  background: var(--brand-gold);
  color: var(--bg-canvas);
  font-size: 0.6rem;
  font-weight: 800;
  letter-spacing: 0.1em;
}

@keyframes aiBannerGlow {
  0%, 100% { box-shadow: 0 0 0 0 color-mix(in oklab, var(--brand-gold) 16%, transparent); }
  50% { box-shadow: 0 0 0 6px color-mix(in oklab, var(--brand-gold) 6%, transparent); }
}

.action-banner--call { border-color: color-mix(in oklab, var(--info) 24%, transparent); }
.action-banner--raise,
.action-banner--all_in { border-color: color-mix(in oklab, var(--brand-gold) 32%, transparent); }
.action-banner--fold { border-color: color-mix(in oklab, var(--danger) 24%, transparent); }

/* ─── Table Felt (The Core) ─── */
.table-felt {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: clamp(1.5rem, 3vw, 2.5rem);
  border: 1px solid color-mix(in oklab, var(--brand-gold) 18%, transparent);
  border-radius: 2rem;
  background:
    radial-gradient(
      ellipse at center,
      color-mix(in oklab, var(--table-felt) 90%, white) 0%,
      var(--table-felt) 50%,
      color-mix(in oklab, var(--table-felt-dark) 92%, black) 100%
    );
  box-shadow:
    inset 0 0 0 0.6rem color-mix(in oklab, var(--table-rail) 86%, black),
    inset 0 0 0 1rem color-mix(in oklab, var(--table-rail-strong) 82%, black),
    var(--shadow-table);
}

.table-felt--pot-pulse .pot-display {
  animation: potPulse 900ms var(--ease-out);
}

.table-center {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-5);
}

.pot-display {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-1);
  min-width: 8rem;
  padding: var(--space-2) var(--space-4);
  border-radius: var(--radius-pill);
  background: color-mix(in oklab, var(--table-rail) 76%, black);
  color: var(--brand-gold);
  position: relative;
}

.pot-display span {
  font-size: var(--text-xs);
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.pot-display strong {
  font-family: var(--font-number);
  font-size: var(--text-2xl);
}

.pot-display__chips {
  position: absolute;
  inset: 0;
  pointer-events: none;
}

.flying-chip {
  position: absolute;
  left: 50%;
  bottom: 50%;
  width: 0.95rem;
  height: 0.95rem;
  margin-left: -0.475rem;
  border: 2px solid color-mix(in oklab, var(--brand-cream) 60%, white);
  border-radius: 50%;
  background: radial-gradient(circle at 35% 35%, color-mix(in oklab, var(--brand-gold) 78%, white), color-mix(in oklab, var(--brand-copper) 82%, black));
  box-shadow: 0 0 0 2px color-mix(in oklab, var(--brand-wine) 22%, transparent);
}

.pot-display__chips--normal .flying-chip { animation: chipFlyNormal 680ms var(--ease-out) both; animation-delay: var(--chip-delay); }
.pot-display__chips--special-100 .flying-chip { animation: chipFlyHundred 820ms var(--ease-out) both; animation-delay: var(--chip-delay); }
.pot-display__chips--special-300 .flying-chip { animation: chipFlyThreeHundred 920ms var(--ease-out) both; animation-delay: var(--chip-delay); }
.pot-display__chips--special-500 .flying-chip { animation: chipFlyFiveHundred 1050ms var(--ease-out) both; animation-delay: var(--chip-delay); }
.pot-display__chips--special-100 .flying-chip {
  background: radial-gradient(circle at 35% 35%, color-mix(in oklab, var(--info) 62%, white), color-mix(in oklab, var(--brand-gold) 72%, black));
}
.pot-display__chips--special-300 .flying-chip {
  background: radial-gradient(circle at 35% 35%, color-mix(in oklab, var(--brand-gold) 82%, white), color-mix(in oklab, var(--danger) 62%, black));
  box-shadow: 0 0 0 2px color-mix(in oklab, var(--brand-gold) 34%, transparent), 0 0 16px color-mix(in oklab, var(--brand-gold) 26%, transparent);
}
.pot-display__chips--special-500 .flying-chip {
  background: radial-gradient(circle at 35% 35%, color-mix(in oklab, white 68%, var(--brand-gold)), color-mix(in oklab, var(--danger) 72%, black));
  box-shadow: 0 0 0 2px color-mix(in oklab, var(--brand-cream) 48%, transparent), 0 0 24px color-mix(in oklab, var(--danger) 30%, transparent);
}

.card-row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
}

/* ─── Poker Cards ─── */
.poker-card {
  width: 5.1rem;
  height: 7.2rem;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 0.7rem;
  border: 1px solid oklch(0.84 0.02 84);
  border-radius: 1rem;
  background: linear-gradient(180deg, color-mix(in oklab, white 92%, var(--brand-cream)) 0%, #e8decb 100%);
  color: #171717;
  box-shadow: 0 12px 24px oklch(0 0 0 / 0.18);
  transform-origin: center center;
  backface-visibility: hidden;
}

.poker-card--hidden {
  align-items: center;
  justify-content: center;
  background: linear-gradient(180deg, color-mix(in oklab, var(--brand-wine) 80%, black), color-mix(in oklab, var(--table-rail) 80%, black));
  color: var(--brand-gold);
  border-color: color-mix(in oklab, var(--brand-gold) 18%, transparent);
}

.poker-card--red { color: #a82029; }

.poker-card--dealt {
  animation: cardDealFlip 760ms var(--ease-out) both;
}

.poker-card--mini {
  width: 3rem;
  height: 4.2rem;
  padding: 0.35rem;
}

.poker-card__rank {
  font-size: 1.25rem;
  line-height: 1;
  font-weight: 800;
}

.poker-card--mini .poker-card__rank { font-size: 0.8rem; }

.poker-card__suit {
  align-self: center;
  font-size: 1.9rem;
  line-height: 1;
}

.poker-card--mini .poker-card__suit { font-size: 1rem; }

.poker-card__back { font-size: 1.8rem; }

.card-row--compact { gap: var(--space-2); }

/* ─── Inline Hand Cards ─── */
.hand-inline {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-2);
}

.hand-inline__label {
  font-size: var(--text-xs);
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: color-mix(in oklab, var(--brand-cream) 70%, var(--table-felt));
}

.hand-inline__cards {
  gap: var(--space-2);
}

.settlement-label {
  margin-top: var(--space-2);
}

/* ─── Action Strip (under table) ─── */
.action-strip {
  padding: var(--space-3);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  background: color-mix(in oklab, var(--bg-panel) 90%, black);
}

.action-strip__info {
  display: flex;
  gap: var(--space-2);
  margin-bottom: var(--space-3);
}

.action-strip__grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: var(--space-2);
}

.wager-builder {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(11.5rem, 14rem);
  align-items: start;
  gap: var(--space-2) var(--space-3);
  margin-top: var(--space-2);
}

.wager-builder__quick {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.wager-chip,
.wager-key {
  min-height: 1.95rem;
  padding: 0 0.55rem;
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  background: color-mix(in oklab, var(--bg-canvas) 70%, black);
  color: var(--text-primary);
  font-family: var(--font-number);
  font-weight: 800;
  cursor: pointer;
  transition:
    transform var(--duration-fast) var(--ease-out),
    border-color var(--duration-fast) var(--ease-out),
    background var(--duration-fast) var(--ease-out);
}

.wager-chip:hover:not(:disabled),
.wager-key:hover:not(:disabled) {
  transform: translateY(-1px);
  border-color: color-mix(in oklab, var(--brand-gold) 38%, transparent);
  background: color-mix(in oklab, var(--brand-gold) 10%, var(--bg-canvas));
}

.wager-chip:disabled,
.wager-key:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.wager-chip--active {
  border-color: color-mix(in oklab, var(--brand-gold) 58%, transparent);
  background: color-mix(in oklab, var(--brand-gold) 18%, var(--bg-canvas));
  color: var(--brand-gold);
}

.wager-box {
  display: flex;
  gap: 0.45rem;
  align-items: center;
}

.wager-box span {
  flex-shrink: 0;
  color: var(--text-secondary);
  font-size: var(--text-xs);
  font-weight: 800;
}

.wager-input {
  flex: 1;
  min-height: 2.1rem;
  min-width: 0;
  padding: 0 0.65rem;
  border: 1px solid var(--border-default);
  border-radius: var(--radius-md);
  background: color-mix(in oklab, var(--bg-canvas) 72%, black);
  color: var(--text-primary);
  font-family: var(--font-number);
}

.wager-input:focus {
  outline: none;
  box-shadow: var(--focus-ring);
  border-color: color-mix(in oklab, var(--brand-gold) 56%, white);
}

.wager-keypad {
  display: grid;
  grid-column: 2;
  grid-row: 1 / span 3;
  grid-template-columns: repeat(3, minmax(2.2rem, 1fr));
  gap: 0.4rem;
  width: 100%;
}

.wager-builder__hint {
  margin: 0;
  color: var(--text-muted);
  font-size: var(--text-xs);
  line-height: 1.35;
}

.wager-key--utility {
  font-family: inherit;
  font-size: var(--text-xs);
}

.settlement-bottom {
  display: flex;
  gap: var(--space-3);
  justify-content: center;
  padding-top: var(--space-3);
}

.settlement-modal {
  position: fixed;
  inset: 0;
  z-index: 40;
  display: grid;
  place-items: center;
  padding: var(--space-5);
  background: color-mix(in oklab, black 54%, transparent);
  backdrop-filter: blur(8px);
}

.settlement-modal__card {
  width: min(680px, 100%);
  max-height: min(760px, calc(100vh - 3rem));
  overflow: auto;
  padding: var(--space-5);
  border: 1px solid color-mix(in oklab, var(--brand-gold) 24%, transparent);
  border-radius: var(--radius-lg);
  background:
    linear-gradient(135deg, color-mix(in oklab, var(--brand-gold) 10%, transparent), transparent 48%),
    color-mix(in oklab, var(--bg-panel) 92%, black);
  box-shadow: var(--shadow-table);
  animation: settlementRise 280ms cubic-bezier(0.22, 1, 0.36, 1) both;
}

.settlement-modal__card--battle {
  width: min(760px, 100%);
  border-color: color-mix(in oklab, var(--brand-gold) 42%, transparent);
  background:
    linear-gradient(145deg, color-mix(in oklab, var(--brand-gold) 16%, transparent), transparent 42%),
    linear-gradient(24deg, color-mix(in oklab, var(--brand-wine) 18%, transparent), transparent 58%),
    color-mix(in oklab, var(--bg-panel) 94%, black);
}

.settlement-modal__head h2 {
  margin-top: var(--space-2);
  font-family: var(--font-display);
  font-size: var(--text-2xl);
}

.settlement-modal__head p:last-child {
  margin-top: var(--space-2);
  color: var(--text-secondary);
}

.settlement-modal__board {
  display: grid;
  gap: var(--space-2);
  margin-top: var(--space-4);
  padding: var(--space-3);
  border: 1px solid color-mix(in oklab, var(--brand-gold) 18%, transparent);
  border-radius: var(--radius-md);
  background: color-mix(in oklab, var(--table-felt) 28%, var(--bg-canvas));
}

.settlement-modal__board > span {
  color: var(--brand-gold);
  font-size: var(--text-xs);
  font-weight: 800;
  letter-spacing: 0.08em;
}

.settlement-modal__players {
  display: grid;
  gap: var(--space-2);
  margin-top: var(--space-4);
}

.settlement-modal__player {
  display: grid;
  grid-template-columns: minmax(9rem, 1fr) minmax(7rem, auto) minmax(5rem, auto);
  gap: var(--space-3);
  align-items: center;
  padding: var(--space-3);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  background: color-mix(in oklab, var(--bg-canvas) 58%, black);
}

.settlement-modal__player--winner {
  border-color: color-mix(in oklab, var(--brand-gold) 36%, transparent);
}

.settlement-modal__player strong {
  display: block;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.settlement-modal__identity small {
  display: block;
  margin-top: 0.25rem;
  color: var(--brand-gold);
  font-weight: 800;
}

.settlement-modal__rank {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 2.3rem;
  margin-right: var(--space-2);
  padding: 0.15rem 0.45rem;
  border: 1px solid color-mix(in oklab, var(--brand-gold) 28%, transparent);
  border-radius: var(--radius-pill);
  background: color-mix(in oklab, var(--brand-gold) 14%, var(--bg-elevated));
  color: var(--brand-gold);
  font-family: var(--font-number);
  font-size: var(--text-xs);
}

.settlement-modal__hand {
  justify-content: center;
}

.settlement-modal__no-cards {
  color: var(--text-muted);
  font-size: var(--text-xs);
}

.settlement-modal__numbers {
  display: grid;
  gap: 0.2rem;
  text-align: right;
}

.settlement-modal__numbers span,
.settlement-modal__numbers small {
  font-family: var(--font-number);
}

.settlement-modal__numbers small {
  color: var(--text-muted);
  font-family: inherit;
  font-weight: 800;
}

.settlement-modal__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
  justify-content: flex-end;
  margin-top: var(--space-5);
}

.profit-win { color: var(--success); }
.profit-loss { color: var(--danger); }

/* ─── Player Sidebar (Right) ─── */
.player-sidebar {
  display: flex;
  flex-direction: column;
  min-height: 0;
  padding: var(--space-3);
}

.player-sidebar__head {
  padding-bottom: var(--space-2);
  border-bottom: 1px solid var(--border-subtle);
  margin-bottom: var(--space-2);
}

.player-sidebar__list {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

/* ─── Player Card ─── */
.player-card {
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  background: color-mix(in oklab, var(--bg-canvas) 60%, black);
  transition:
    padding var(--duration-fast) var(--ease-out),
    border-color var(--duration-fast) var(--ease-out),
    background var(--duration-fast) var(--ease-out),
    box-shadow var(--duration-fast) var(--ease-out);
}

.player-card--active {
  padding: var(--space-3);
  border-color: color-mix(in oklab, var(--brand-gold) 58%, transparent);
  background:
    linear-gradient(135deg, color-mix(in oklab, var(--brand-gold) 11%, transparent), transparent 58%),
    color-mix(in oklab, var(--bg-canvas) 72%, black);
  box-shadow:
    0 0 0 2px color-mix(in oklab, var(--brand-gold) 18%, transparent),
    0 14px 30px color-mix(in oklab, black 26%, transparent);
}

.player-card--thinking {
  border-color: color-mix(in oklab, var(--brand-gold) 38%, transparent);
  box-shadow: 0 0 0 2px color-mix(in oklab, var(--brand-gold) 12%, transparent);
}

.player-card--me {
  border-color: color-mix(in oklab, var(--brand-gold) 24%, transparent);
  background: color-mix(in oklab, var(--brand-gold) 4%, var(--bg-canvas));
}

.player-card--winner {
  border-color: color-mix(in oklab, var(--brand-gold) 40%, transparent);
  box-shadow: 0 8px 20px color-mix(in oklab, var(--brand-gold) 10%, transparent);
}

.player-card--folded {
  opacity: 0.45;
}

.player-card__row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.player-card--active .player-card__row {
  gap: var(--space-3);
}

.player-card__avatar {
  position: relative;
  flex-shrink: 0;
}

.player-card--active .base-avatar {
  border-color: color-mix(in oklab, var(--brand-gold) 54%, transparent);
  box-shadow:
    0 0 0 3px color-mix(in oklab, var(--brand-gold) 14%, transparent),
    inset 0 1px 0 oklch(1 0 0 / 0.08);
}

.player-card__dots {
  position: absolute;
  right: -0.1rem;
  bottom: -0.1rem;
  display: inline-flex;
  gap: 0.14rem;
  padding: 0.12rem 0.24rem;
  border-radius: var(--radius-pill);
  background: color-mix(in oklab, var(--brand-gold) 18%, var(--bg-panel));
}

.player-card__dots span {
  width: 0.24rem;
  height: 0.24rem;
  border-radius: 50%;
  background: var(--brand-gold);
  animation: blink 1s infinite ease-in-out;
}

.player-card__dots span:nth-child(2) { animation-delay: 0.15s; }
.player-card__dots span:nth-child(3) { animation-delay: 0.3s; }

.player-card__main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
}

.player-card__name {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.player-card--active .player-card__name {
  color: var(--brand-cream);
  font-size: var(--text-md);
}

.player-card__ai {
  display: inline-block;
  margin-left: 0.3rem;
  padding: 0 0.3rem;
  border-radius: var(--radius-pill);
  background: color-mix(in oklab, var(--brand-gold) 20%, transparent);
  color: var(--brand-gold);
  font-size: 0.6rem;
  font-weight: 800;
  letter-spacing: 0.06em;
  vertical-align: middle;
}

.player-card__owner {
  display: inline-block;
  margin-left: 0.3rem;
  padding: 0 0.3rem;
  border-radius: var(--radius-pill);
  background: color-mix(in oklab, var(--brand-gold) 18%, transparent);
  color: var(--brand-gold);
  font-size: 0.6rem;
  font-weight: 800;
  vertical-align: middle;
}

.player-card__self {
  display: inline-block;
  margin-left: 0.3rem;
  padding: 0 0.3rem;
  border-radius: var(--radius-pill);
  background: color-mix(in oklab, var(--success) 18%, transparent);
  color: var(--success);
  font-size: 0.6rem;
  font-weight: 800;
  vertical-align: middle;
}

.player-card__stack {
  font-family: var(--font-number);
  font-size: var(--text-xs);
  color: var(--text-muted);
}

.player-card__seat {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.25rem;
  color: var(--text-muted);
  font-size: 0.68rem;
  line-height: 1.25;
}

.player-card__seat b {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 1.85rem;
  min-height: 1.15rem;
  padding: 0 0.3rem;
  border: 1px solid color-mix(in oklab, var(--brand-gold) 26%, transparent);
  border-radius: var(--radius-sm);
  background: color-mix(in oklab, var(--brand-gold) 10%, var(--bg-elevated));
  color: var(--brand-gold);
  font-size: 0.62rem;
  font-weight: 800;
}

.player-card__right {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.15rem;
  flex-shrink: 0;
}

.player-card__bet {
  font-family: var(--font-number);
  font-size: var(--text-xs);
  color: var(--brand-gold);
}

.player-card__ready {
  padding: 0.12rem 0.45rem;
  border-radius: var(--radius-pill);
  border: 1px solid color-mix(in oklab, var(--text-muted) 22%, transparent);
  color: var(--text-muted);
  font-size: 0.65rem;
  font-weight: 800;
}

.player-card__ready--on {
  border-color: color-mix(in oklab, var(--success) 35%, transparent);
  background: color-mix(in oklab, var(--success) 10%, var(--bg-elevated));
  color: var(--success);
}

.player-card__decision {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  min-height: 2.15rem;
  margin-top: var(--space-2);
  padding: 0 var(--space-3);
  border: 1px solid color-mix(in oklab, var(--brand-gold) 24%, transparent);
  border-radius: var(--radius-sm);
  background: color-mix(in oklab, var(--brand-gold) 9%, var(--bg-elevated));
  color: var(--brand-cream);
}

.player-card__decision span {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: var(--text-xs);
  font-weight: 700;
}

.player-card__decision strong {
  flex-shrink: 0;
  color: var(--brand-gold);
  font-family: var(--font-number);
  font-size: var(--text-sm);
}

.player-card__action-row {
  margin-top: var(--space-1);
}

.player-card__action-pill {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: 0.2rem 0.6rem;
  border-radius: var(--radius-pill);
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.03em;
  background: color-mix(in oklab, var(--bg-elevated) 60%, black);
  border: 1px solid var(--border-subtle);
  color: var(--text-secondary);
}

.player-card__action-amount {
  font-family: var(--font-number);
  opacity: 0.85;
}

.player-card__action-pill--fold {
  color: color-mix(in oklab, var(--danger) 78%, white);
  border-color: color-mix(in oklab, var(--danger) 20%, transparent);
  background: color-mix(in oklab, var(--danger) 8%, var(--bg-elevated));
}

.player-card__action-pill--call {
  color: color-mix(in oklab, var(--info) 78%, white);
  border-color: color-mix(in oklab, var(--info) 20%, transparent);
  background: color-mix(in oklab, var(--info) 8%, var(--bg-elevated));
}

.player-card__action-pill--raise,
.player-card__action-pill--all_in {
  color: var(--brand-gold);
  border-color: color-mix(in oklab, var(--brand-gold) 20%, transparent);
  background: color-mix(in oklab, var(--brand-gold) 8%, var(--bg-elevated));
}

.player-card__action-pill--bet {
  color: var(--brand-gold);
  border-color: color-mix(in oklab, var(--brand-gold) 20%, transparent);
  background: color-mix(in oklab, var(--brand-gold) 8%, var(--bg-elevated));
}

.player-card__action-pill--check {
  color: var(--text-muted);
}

.player-card__showdown {
  margin-top: var(--space-2);
  padding-top: var(--space-2);
  border-top: 1px solid var(--border-subtle);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-1);
}

.player-card__hand-name {
  font-size: var(--text-xs);
  color: var(--brand-gold);
  font-weight: 600;
}

.player-card__profit {
  font-family: var(--font-number);
  font-size: var(--text-sm);
  font-weight: 700;
}

.player-card__profit--win { color: var(--success); }
.player-card__profit--lose { color: var(--danger); }

/* ─── Turn Meter ─── */
.turn-meter {
  height: 0.3rem;
  margin-top: var(--space-1);
  border-radius: var(--radius-pill);
  background: color-mix(in oklab, var(--bg-canvas) 76%, black);
  overflow: hidden;
}

.turn-meter__bar {
  height: 100%;
  background: linear-gradient(90deg, color-mix(in oklab, var(--danger) 72%, white), color-mix(in oklab, var(--brand-gold) 82%, white));
  transform-origin: left center;
}

/* ─── Animations ─── */
.card-pop-enter-active {
  transition: transform 240ms var(--ease-out), opacity 240ms var(--ease-out);
}

.card-pop-enter-from {
  opacity: 0;
  transform: translateY(0.75rem) scale(0.96);
}

@keyframes blink {
  0%, 80%, 100% { transform: translateY(0); opacity: 0.4; }
  40% { transform: translateY(-4px); opacity: 1; }
}

@keyframes potPulse {
  0% { transform: scale(1); }
  40% { transform: scale(1.06); }
  100% { transform: scale(1); }
}

@keyframes cardDealFlip {
  0% {
    opacity: 0;
    transform: translateY(-1.4rem) rotateY(88deg) scale(0.92);
    filter: brightness(0.65);
  }
  42% {
    opacity: 1;
    transform: translateY(0.15rem) rotateY(8deg) scale(1.04);
    filter: brightness(1.08);
  }
  100% {
    opacity: 1;
    transform: translateY(0) rotateY(0deg) scale(1);
    filter: brightness(1);
  }
}

@keyframes settlementRise {
  0% { opacity: 0; transform: translateY(1rem) scale(0.98); }
  100% { opacity: 1; transform: translateY(0) scale(1); }
}

@keyframes chipFlyNormal {
  0% { opacity: 0; transform: translate(0, 0) scale(0.6); }
  20% { opacity: 1; }
  100% { opacity: 0; transform: translate(var(--chip-x), var(--chip-y)) scale(1.05); }
}

@keyframes chipFlyHundred {
  0% { opacity: 0; transform: translate(0, 0) scale(0.7); }
  18% { opacity: 1; }
  64% { opacity: 1; transform: translate(calc(var(--chip-x) * 0.55), calc(var(--chip-y) - 18px)) rotate(var(--chip-tilt)) scale(1.2); }
  100% { opacity: 0; transform: translate(var(--chip-x), calc(var(--chip-y) - 34px)) rotate(var(--chip-tilt)) scale(1.08); }
}

@keyframes chipFlyThreeHundred {
  0% { opacity: 0; transform: translate(0, 0) scale(0.8); }
  14% { opacity: 1; }
  45% { opacity: 1; transform: translate(calc(var(--chip-x) * -0.25), calc(var(--chip-y) - 30px)) rotate(calc(var(--chip-tilt) * -0.8)) scale(1.3); }
  100% { opacity: 0; transform: translate(calc(var(--chip-x) * 1.25), calc(var(--chip-y) - 58px)) rotate(var(--chip-tilt)) scale(1.12); }
}

@keyframes chipFlyFiveHundred {
  0% { opacity: 0; transform: translate(0, 0) rotate(0deg) scale(0.74); }
  12% { opacity: 1; }
  38% { opacity: 1; transform: translate(calc(var(--chip-x) * 0.35), calc(var(--chip-y) - 46px)) rotate(var(--chip-tilt)) scale(1.42); }
  72% { opacity: 0.85; transform: translate(calc(var(--chip-x) * -0.65), calc(var(--chip-y) - 74px)) rotate(calc(var(--chip-tilt) * -1.4)) scale(1.08); }
  100% { opacity: 0; transform: translate(calc(var(--chip-x) * 1.45), calc(var(--chip-y) - 90px)) rotate(calc(var(--chip-tilt) * 1.8)) scale(0.92); }
}

@media (prefers-reduced-motion: reduce) {
  .flying-chip,
  .table-felt--pot-pulse .pot-display,
  .settlement-modal__card,
  .poker-card--dealt,
  .player-card__dots span {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
  }
}

/* ─── Responsive ─── */
@media (max-width: 960px) {
  .game-body {
    grid-template-columns: 1fr;
  }

  .player-sidebar {
    max-height: 260px;
  }

  .player-sidebar__list {
    flex-direction: row;
    flex-wrap: nowrap;
    overflow-x: auto;
    overflow-y: hidden;
  }

  .player-card {
    min-width: 180px;
    flex-shrink: 0;
  }

  .action-strip__grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 640px) {
  .game-header {
    flex-direction: column;
    align-items: stretch;
    gap: var(--space-2);
  }

  .game-header__right {
    justify-content: flex-end;
  }

  .action-strip__grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .wager-builder {
    grid-template-columns: 1fr;
  }

  .wager-keypad {
    grid-column: auto;
    grid-row: auto;
    grid-template-columns: repeat(4, minmax(2rem, 1fr));
  }

  .poker-card {
    width: 4.2rem;
    height: 6rem;
    padding: 0.5rem;
  }

  .poker-card__rank { font-size: 1rem; }
  .poker-card__suit { font-size: 1.4rem; }

  .settlement-modal {
    padding: var(--space-3);
  }

  .settlement-modal__player {
    grid-template-columns: 1fr;
    align-items: stretch;
  }

  .settlement-modal__hand {
    justify-content: flex-start;
  }

  .settlement-modal__numbers {
    text-align: left;
  }
}
</style>

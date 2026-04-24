<template>
  <div class="page-shell profile-page">
    <section class="profile-hero surface-panel grain-overlay">
      <div class="profile-identity">
        <label class="avatar-uploader" :class="{ 'avatar-uploader--busy': uploading }">
          <BaseAvatar :src="profile?.avatar_url" :name="profile?.username" size="xl" />
          <input type="file" accept="image/png,image/jpeg,image/webp,image/gif" @change="handleAvatarChange" />
          <span>{{ uploading ? '上传中' : '更换头像' }}</span>
        </label>

        <div>
          <p class="section-eyebrow">我的档案</p>
          <h1 class="page-title">{{ profile?.username || '牌手' }}</h1>
          <p class="page-subtitle">头像会同步显示在房间座位、牌桌列表和排行榜里。</p>
        </div>
      </div>

      <div class="profile-numbers">
        <article>
          <span>评分</span>
          <strong>{{ profile?.rating ?? 1200 }}</strong>
        </article>
        <article>
          <span>筹码</span>
          <strong>{{ profile?.chips ?? 10000 }}</strong>
        </article>
        <article>
          <span>胜率</span>
          <strong>{{ profile?.win_rate ?? 0 }}%</strong>
        </article>
      </div>
    </section>

    <p v-if="message" class="feedback-banner success">{{ message }}</p>
    <p v-if="errorMessage" class="feedback-banner error">{{ errorMessage }}</p>

    <section class="profile-layout">
      <article class="profile-card surface-panel">
        <div class="section-head">
          <div>
            <p class="section-eyebrow">基础信息</p>
            <h2>改一个牌桌上能认出来的名字</h2>
          </div>
        </div>

        <form class="profile-form" @submit.prevent="saveProfile">
          <label>
            <span>昵称</span>
            <input v-model.trim="form.username" maxlength="50" placeholder="输入昵称" />
          </label>

          <BaseButton :loading="saving" :disabled="saving || !form.username" type="submit">保存资料</BaseButton>
        </form>
      </article>

      <article class="profile-card surface-panel">
        <div class="section-head">
          <div>
            <p class="section-eyebrow">技术风格</p>
            <h2>{{ technique?.style_title || '等待更多手牌' }}</h2>
          </div>
        </div>

        <p class="style-summary">{{ technique?.style_summary || '完成几局后，这里会开始生成你的打法画像。' }}</p>

        <div class="radar-wrap">
          <svg viewBox="0 0 240 240" role="img" aria-label="六维技术风格图">
            <polygon class="radar-grid" points="120,26 201,73 201,167 120,214 39,167 39,73" />
            <polygon class="radar-grid radar-grid--inner" points="120,58 173,89 173,151 120,182 67,151 67,89" />
            <polygon class="radar-shape" :points="radarPoints" />
            <circle v-for="point in radarDots" :key="point.label" :cx="point.x" :cy="point.y" r="3.5" />
          </svg>

          <div class="metric-list">
            <article v-for="metric in metrics" :key="metric.key" class="metric-row">
              <div>
                <strong>{{ metric.label }}</strong>
                <span>{{ metric.note }}</span>
              </div>
              <b>{{ metric.value }}</b>
            </article>
          </div>
        </div>
      </article>
    </section>

    <section class="profile-stats surface-panel">
      <article>
        <span>已结算手牌</span>
        <strong>{{ technique?.hands_played ?? 0 }}</strong>
      </article>
      <article>
        <span>行动次数</span>
        <strong>{{ technique?.actions_taken ?? 0 }}</strong>
      </article>
      <article>
        <span>入池倾向</span>
        <strong>{{ technique?.vpip_rate ?? 0 }}%</strong>
      </article>
      <article>
        <span>加注频率</span>
        <strong>{{ technique?.raise_rate ?? 0 }}%</strong>
      </article>
      <article>
        <span>净收益</span>
        <strong>{{ signedNumber(technique?.net_profit ?? 0) }}</strong>
      </article>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import axios from 'axios'
import BaseAvatar from '@/components/BaseAvatar.vue'
import BaseButton from '@/components/BaseButton.vue'
import request from '@/api/request'
import { useAuthStore } from '@/stores/auth'

type TechniqueMetric = {
  key: string
  label: string
  value: number
  note: string
}

type Technique = {
  hands_played: number
  actions_taken: number
  vpip_rate: number
  raise_rate: number
  fold_rate: number
  showdown_rate: number
  net_profit: number
  style_title: string
  style_summary: string
  metrics: TechniqueMetric[]
}

const authStore = useAuthStore()
const profile = ref<any>(null)
const technique = ref<Technique | null>(null)
const saving = ref(false)
const uploading = ref(false)
const message = ref('')
const errorMessage = ref('')
const form = reactive({ username: '' })

const metrics = computed(() => technique.value?.metrics || defaultMetrics)
const radarPoints = computed(() => makeRadarPoints(metrics.value.map((metric) => metric.value)))
const radarDots = computed(() => makeRadarDots(metrics.value.map((metric) => metric.value), metrics.value.map((metric) => metric.label)))

const defaultMetrics: TechniqueMetric[] = [
  { key: 'aggression', label: '进攻', value: 0, note: '下注、加注和全下频率' },
  { key: 'patience', label: '耐心', value: 0, note: '弃牌选择与入池克制' },
  { key: 'pressure', label: '压迫', value: 0, note: '持续施压与前三率' },
  { key: 'reading', label: '读牌', value: 0, note: '摊牌表现和胜率' },
  { key: 'survival', label: '存活', value: 0, note: '名次稳定性和盈利' },
  { key: 'discipline', label: '纪律', value: 0, note: '亏损控制和节奏稳定' },
]

onMounted(() => {
  void loadProfile()
})

async function loadProfile() {
  errorMessage.value = ''
  try {
    const [profileRes, techniqueRes] = await Promise.all([
      authStore.fetchMe(),
      request.get<Technique>('/users/me/technique'),
    ])
    profile.value = profileRes
    technique.value = techniqueRes
    form.username = profileRes?.username || ''
  } catch (error) {
    errorMessage.value = readError(error, '读取档案失败')
  }
}

async function saveProfile() {
  saving.value = true
  message.value = ''
  errorMessage.value = ''
  try {
    profile.value = await request.patch('/users/me', { username: form.username })
    authStore.user = profile.value
    message.value = '资料已保存'
  } catch (error) {
    errorMessage.value = readError(error, '保存失败')
  } finally {
    saving.value = false
  }
}

async function handleAvatarChange(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return

  uploading.value = true
  message.value = ''
  errorMessage.value = ''
  try {
    const data = new FormData()
    data.append('avatar', file)
    profile.value = await request.post('/users/me/avatar', data, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    authStore.user = profile.value
    message.value = '头像已更新'
  } catch (error) {
    errorMessage.value = readError(error, '头像上传失败')
  } finally {
    uploading.value = false
    input.value = ''
  }
}

function makeRadarPoints(values: number[]) {
  return makeRadarDots(values, []).map((point) => `${point.x},${point.y}`).join(' ')
}

function makeRadarDots(values: number[], labels: string[]) {
  const center = 120
  const radius = 94
  return values.map((value, index) => {
    const angle = -Math.PI / 2 + (Math.PI * 2 * index) / 6
    const distance = radius * Math.max(0, Math.min(100, value)) / 100
    return {
      label: labels[index] || `${index}`,
      x: Number((center + Math.cos(angle) * distance).toFixed(2)),
      y: Number((center + Math.sin(angle) * distance).toFixed(2)),
    }
  })
}

function signedNumber(value: number) {
  return value > 0 ? `+${value}` : `${value}`
}

function readError(error: unknown, fallback: string) {
  if (axios.isAxiosError(error)) {
    return error.response?.data?.detail || fallback
  }
  return fallback
}
</script>

<style lang="scss" scoped>
.profile-page {
  gap: var(--space-6);
}

.profile-hero {
  display: flex;
  justify-content: space-between;
  gap: var(--space-5);
  align-items: center;
  padding: var(--space-5);
}

.profile-identity {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  min-width: 0;
}

.avatar-uploader {
  display: grid;
  justify-items: center;
  gap: var(--space-2);
  color: var(--brand-gold);
  cursor: pointer;
}

.avatar-uploader input {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
  pointer-events: none;
}

.avatar-uploader span {
  font-size: var(--text-xs);
}

.avatar-uploader--busy {
  opacity: 0.72;
  pointer-events: none;
}

.profile-numbers,
.profile-stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-3);
}

.profile-numbers article,
.profile-stats article {
  min-width: 8rem;
  padding: var(--space-3);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  background: color-mix(in oklab, var(--bg-canvas) 64%, black);
}

.profile-numbers span,
.profile-stats span,
.metric-row span,
.style-summary {
  color: var(--text-secondary);
}

.profile-numbers strong,
.profile-stats strong {
  display: block;
  margin-top: var(--space-1);
  font-family: var(--font-display);
  font-size: var(--text-xl);
}

.profile-layout {
  display: grid;
  grid-template-columns: minmax(18rem, 0.72fr) minmax(0, 1.28fr);
  gap: var(--space-5);
}

.profile-card,
.profile-stats {
  padding: var(--space-5);
}

.profile-form {
  display: grid;
  gap: var(--space-4);
  margin-top: var(--space-5);
}

.profile-form label {
  display: grid;
  gap: var(--space-2);
}

.profile-form input {
  min-height: 3rem;
  padding: 0 var(--space-3);
  border: 1px solid var(--border-default);
  border-radius: var(--radius-sm);
  background: color-mix(in oklab, var(--bg-canvas) 78%, black);
  color: var(--text-primary);
}

.style-summary {
  margin-top: var(--space-3);
}

.radar-wrap {
  display: grid;
  grid-template-columns: minmax(13rem, 18rem) minmax(0, 1fr);
  gap: var(--space-5);
  align-items: center;
  margin-top: var(--space-5);
}

.radar-wrap svg {
  width: 100%;
  aspect-ratio: 1;
}

.radar-grid {
  fill: color-mix(in oklab, var(--brand-gold) 7%, transparent);
  stroke: color-mix(in oklab, var(--brand-gold) 38%, transparent);
  stroke-width: 1.5;
}

.radar-grid--inner {
  fill: transparent;
  stroke: color-mix(in oklab, var(--brand-gold) 20%, transparent);
}

.radar-shape {
  fill: color-mix(in oklab, var(--brand-gold) 34%, transparent);
  stroke: var(--brand-gold);
  stroke-width: 3;
}

.radar-wrap circle {
  fill: var(--brand-gold);
}

.metric-list {
  display: grid;
  gap: var(--space-3);
}

.metric-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 3rem;
  gap: var(--space-3);
  align-items: center;
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--border-subtle);
}

.metric-row strong,
.metric-row span {
  display: block;
}

.metric-row b {
  color: var(--brand-gold);
  font-family: var(--font-display);
  font-size: var(--text-xl);
  text-align: right;
}

.profile-stats {
  grid-template-columns: repeat(5, minmax(0, 1fr));
}

@media (max-width: 980px) {
  .profile-hero,
  .profile-layout,
  .radar-wrap {
    grid-template-columns: 1fr;
  }

  .profile-hero {
    align-items: stretch;
    flex-direction: column;
  }

  .profile-stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .profile-identity,
  .profile-numbers {
    align-items: stretch;
    grid-template-columns: 1fr;
    flex-direction: column;
  }

  .profile-stats {
    grid-template-columns: 1fr;
  }
}
</style>

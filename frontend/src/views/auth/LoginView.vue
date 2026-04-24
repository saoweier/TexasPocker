<template>
  <div class="auth-card surface-panel grain-overlay">
    <div class="auth-card__head">
      <p class="section-eyebrow">返回牌局</p>
      <h2>登录大厅</h2>
      <p>先完成登录，再进入房间、准备、开局与牌桌流程。</p>
    </div>

    <form class="auth-form" @submit.prevent="handleLogin">
      <BaseInput
        v-model="form.email"
        type="email"
        label="邮箱"
        placeholder="you@example.com"
        autocomplete="email"
        required
      />

      <BaseInput
        v-model="form.password"
        type="password"
        label="密码"
        placeholder="至少 6 位"
        autocomplete="current-password"
        required
      />

      <p v-if="errorMessage" class="feedback-banner error">{{ errorMessage }}</p>

      <BaseButton type="submit" size="lg" full-width :loading="loading">
        {{ loading ? '登录中...' : '进入大厅' }}
      </BaseButton>
    </form>

    <div class="auth-card__foot">
      <span>还没有账号？</span>
      <router-link to="/register">立即注册</router-link>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import BaseButton from '@/components/BaseButton.vue'
import BaseInput from '@/components/BaseInput.vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()

const form = ref({ email: '', password: '' })
const loading = ref(false)
const errorMessage = ref('')

async function handleLogin() {
  loading.value = true
  errorMessage.value = ''

  try {
    await authStore.login(form.value.email, form.value.password)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/lobby'
    router.push(redirect)
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '登录失败，请检查邮箱和密码。'
    } else {
      errorMessage.value = '登录失败，请稍后再试。'
    }
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.auth-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
  padding: clamp(1.5rem, 3vw, 2.25rem);
}

.auth-card__head h2 {
  margin-top: var(--space-3);
  font-family: var(--font-display);
  font-size: clamp(2rem, 4vw, 2.75rem);
}

.auth-card__head p:last-child {
  margin-top: var(--space-3);
  color: var(--text-secondary);
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.auth-card__foot {
  display: flex;
  justify-content: center;
  gap: var(--space-2);
  color: var(--text-secondary);
  font-size: var(--text-sm);
}

.auth-card__foot a {
  color: var(--brand-gold);
}
</style>

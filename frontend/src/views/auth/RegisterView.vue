<template>
  <div class="auth-card surface-panel grain-overlay">
    <div class="auth-card__head">
      <p class="section-eyebrow">新玩家入座</p>
      <h2>创建账号</h2>
      <p>注册完成后即可返回大厅，创建本地房间或加入正在等待的牌局。</p>
    </div>

    <form class="auth-form" @submit.prevent="handleRegister">
      <BaseInput
        v-model="form.email"
        type="email"
        label="邮箱"
        placeholder="you@example.com"
        autocomplete="email"
        required
      />

      <BaseInput
        v-model="form.username"
        label="用户名"
        placeholder="3 到 50 个字符"
        autocomplete="username"
        required
      />

      <BaseInput
        v-model="form.password"
        type="password"
        label="密码"
        placeholder="至少 6 位"
        autocomplete="new-password"
        required
      />

      <p v-if="errorMessage" class="feedback-banner error">{{ errorMessage }}</p>

      <BaseButton type="submit" size="lg" full-width :loading="loading">
        {{ loading ? '注册中...' : '完成注册' }}
      </BaseButton>
    </form>

    <div class="auth-card__foot">
      <span>已有账号？</span>
      <router-link to="/login">立即登录</router-link>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import axios from 'axios'
import BaseButton from '@/components/BaseButton.vue'
import BaseInput from '@/components/BaseInput.vue'
import request from '@/api/request'

const router = useRouter()

const form = ref({ email: '', username: '', password: '' })
const loading = ref(false)
const errorMessage = ref('')

async function handleRegister() {
  loading.value = true
  errorMessage.value = ''

  try {
    await request.post('/auth/register', form.value)
    router.push('/login')
  } catch (error) {
    if (axios.isAxiosError(error)) {
      errorMessage.value = error.response?.data?.detail || '注册失败，请检查输入内容。'
    } else {
      errorMessage.value = '注册失败，请稍后再试。'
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

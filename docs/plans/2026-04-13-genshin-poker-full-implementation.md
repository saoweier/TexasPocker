# Genshin Poker - Full Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan in parallel batches.

**Goal:** Build a complete Genshin Poker game - Vue 3 + FastAPI full-stack application with Texas Hold'em game engine and 50 AI characters.

**Architecture:** 
- Frontend: Vue 3 + Vite + TypeScript + Pinia + Vue Router
- Backend: FastAPI + SQLAlchemy 2.x + Alembic + PostgreSQL + Redis + WebSocket
- Game Engine: Texas Hold'em with proper hand ranking, side pot settlement, and AI decision system
- Deployment: LAN-friendly, FastAPI serves both API and static files

**Tech Stack:** Python 3.11+, Node.js 18+, PostgreSQL 15+, Redis 7+

---

## Phase A: Project Initialization

### Task A1: Initialize Backend Project Structure

**Files:**
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/deps.py`
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/security.py`
- Create: `backend/app/core/exceptions.py`
- Create: `backend/app/core/constants.py`
- Create: `backend/app/db/__init__.py`
- Create: `backend/app/db/session.py`
- Create: `backend/app/db/base.py`
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/schemas/common.py`
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/engine/__init__.py`
- Create: `backend/app/ws/__init__.py`
- Create: `backend/app/tasks/__init__.py`
- Create: `backend/app/repositories/__init__.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/requirements.txt`
- Create: `backend/alembic.ini`
- Create: `backend/alembic/__init__.py`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/script.py.mako`

**Step 1: Create requirements.txt**

```txt
fastapi==0.109.2
uvicorn[standard]==0.27.1
sqlalchemy==2.0.25
alembic==1.13.1
asyncpg==0.29.0
psycopg2-binary==2.9.9
redis==5.0.1
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.9
pydantic==2.6.1
pydantic-settings==2.1.0
email-validator==2.1.0.post1
websockets==12.0
aioredis==2.0.1
python-ulid==2.2.0
httpx==0.26.0
pytest==8.0.0
pytest-asyncio==0.23.4
pytest-cov==4.1.0
```

**Step 2: Create core/config.py**

```python
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    PROJECT_NAME: str = "Genshin Poker"
    VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api"
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/genshin_poker"
    DATABASE_URL_SYNC: str = "postgresql://postgres:postgres@localhost:5432/genshin_poker"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS
    BACKEND_CORS_ORIGINS: list[str] = ["*"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
```

**Step 3: Create main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.api import deps

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": settings.VERSION}

@app.get("/")
async def root():
    return {"message": "Genshin Poker API", "version": settings.VERSION}
```

**Step 4: Verify backend structure**

Run: `ls -la backend/app/`
Expected: Directory structure created

---

### Task A2: Initialize Frontend Project Structure

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.ts`
- Create: `frontend/src/App.vue`
- Create: `frontend/src/router/index.ts`
- Create: `frontend/src/stores/auth.ts`
- Create: `frontend/src/stores/user.ts`
- Create: `frontend/src/stores/lobby.ts`
- Create: `frontend/src/stores/room.ts`
- Create: `frontend/src/stores/game.ts`
- Create: `frontend/src/stores/socket.ts`
- Create: `frontend/src/api/request.ts`
- Create: `frontend/src/types/index.ts`
- Create: `frontend/src/styles/tokens.css`
- Create: `frontend/src/styles/theme.css`
- Create: `frontend/src/styles/motion.css`
- Create: `frontend/src/styles/reset.css`
- Create: `frontend/src/layouts/AuthLayout.vue`
- Create: `frontend/src/layouts/MainLayout.vue`
- Create: `frontend/src/layouts/GameLayout.vue`
- Create: `frontend/src/components/base/BaseButton.vue`
- Create: `frontend/src/components/base/BaseInput.vue`
- Create: `frontend/src/components/base/BaseAvatar.vue`
- Create: `frontend/src/views/auth/LoginView.vue`
- Create: `frontend/src/views/auth/RegisterView.vue`
- Create: `frontend/src/views/lobby/LobbyView.vue`
- Create: `frontend/src/views/room/RoomView.vue`
- Create: `frontend/src/views/game/GameView.vue`

**Step 1: Create package.json**

```json
{
  "name": "genshin-poker-frontend",
  "version": "0.1.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vue-tsc && vite build",
    "preview": "vite preview",
    "type-check": "vue-tsc --noEmit",
    "lint": "eslint . --ext .vue,.ts,.tsx --fix"
  },
  "dependencies": {
    "vue": "^3.4.21",
    "vue-router": "^4.3.0",
    "pinia": "^2.1.7",
    "axios": "^1.6.7",
    "@vueuse/core": "^10.9.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.0.4",
    "typescript": "^5.3.3",
    "vite": "^5.1.4",
    "vue-tsc": "^2.0.6",
    "@types/node": "^20.11.24",
    "sass": "^1.71.1"
  }
}
```

**Step 2: Create vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      },
      '/ws': {
        target: 'ws://localhost:8000',
        ws: true
      }
    }
  }
})
```

**Step 3: Create tokens.css**

```css
:root {
  /* Background */
  --bg-canvas: oklch(0.18 0.02 40);
  --bg-panel: oklch(0.24 0.03 38);
  --bg-soft: oklch(0.92 0.03 85);
  --bg-elevated: oklch(0.28 0.03 40);

  /* Brand */
  --brand-wine: oklch(0.46 0.14 20);
  --brand-gold: oklch(0.74 0.12 82);
  --brand-copper: oklch(0.54 0.08 55);

  /* Table */
  --table-felt: oklch(0.32 0.06 155);
  --table-rail: oklch(0.26 0.03 42);
  --chip-highlight: oklch(0.74 0.12 82);

  /* Semantic */
  --success: oklch(0.55 0.12 145);
  --warning: oklch(0.70 0.15 75);
  --danger: oklch(0.50 0.18 25);
  --info: oklch(0.55 0.08 200);

  /* Text */
  --text-primary: oklch(0.93 0.01 80);
  --text-secondary: oklch(0.78 0.02 70);
  --text-muted: oklch(0.62 0.02 65);
  --text-inverse: oklch(0.15 0.02 40);

  /* Spacing */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 24px;
  --space-6: 32px;
  --space-7: 48px;
  --space-8: 64px;

  /* Radius */
  --radius-sm: 8px;
  --radius-md: 14px;
  --radius-lg: 22px;
  --radius-pill: 999px;

  /* Shadows */
  --shadow-soft: 0 10px 30px oklch(0 0 0 / 0.22);
  --shadow-panel: 0 16px 40px oklch(0 0 0 / 0.28);
  --shadow-button: 0 4px 12px oklch(0 0 0 / 0.15);

  /* Typography */
  --font-display: 'Noto Serif SC', serif;
  --font-body: 'Inter', 'Noto Sans SC', sans-serif;
  --font-number: 'JetBrains Mono', monospace;

  /* Font sizes */
  --text-xs: 0.75rem;
  --text-sm: 0.875rem;
  --text-base: 1rem;
  --text-lg: 1.125rem;
  --text-xl: 1.25rem;
  --text-2xl: 1.5rem;
  --text-3xl: 1.875rem;
  --text-4xl: 2.25rem;
}
```

**Step 4: Create AuthLayout.vue**

```vue
<template>
  <div class="auth-layout">
    <div class="auth-background">
      <div class="auth-content">
        <slot />
      </div>
    </div>
  </div>
</template>

<style lang="scss" scoped>
.auth-layout {
  min-height: 100vh;
  background: var(--bg-canvas);
}

.auth-background {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(
    135deg,
    var(--bg-canvas) 0%,
    var(--bg-panel) 50%,
    var(--brand-wine) 100%
  );
}

.auth-content {
  width: 100%;
  max-width: 420px;
  padding: var(--space-6);
}
</style>
```

---

### Task A3: Install Dependencies and Verify

**Step 1: Install backend dependencies**

Run: `cd backend && pip install -r requirements.txt`
Expected: All packages installed successfully

**Step 2: Install frontend dependencies**

Run: `cd frontend && npm install`
Expected: All packages installed successfully

**Step 3: Verify frontend dev server starts**

Run: `cd frontend && npm run dev`
Expected: Vite dev server running on port 3000

---

## Phase B: Design Tokens & Base Frontend

### Task B1: Complete Design Token System

**Files:**
- Modify: `frontend/src/styles/tokens.css`
- Create: `frontend/src/styles/theme.css`
- Create: `frontend/src/styles/motion.css`
- Create: `frontend/src/styles/utilities.css`

**Step 1: Expand theme.css**

```css
/* Component-level theming */
.btn-primary {
  background: var(--brand-wine);
  color: var(--text-primary);
  border: 1px solid var(--brand-gold);
  
  &:hover {
    background: color-mix(in oklab, var(--brand-wine) 85%, white);
    box-shadow: var(--shadow-button);
  }
  
  &:active {
    transform: scale(0.98);
  }
  
  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
}

.btn-secondary {
  background: transparent;
  color: var(--text-primary);
  border: 1px solid var(--brand-copper);
  
  &:hover {
    background: var(--bg-elevated);
  }
}

.panel {
  background: var(--bg-panel);
  border-radius: var(--radius-md);
  border: 1px solid color-mix(in oklab, var(--brand-gold) 20%, transparent);
  box-shadow: var(--shadow-panel);
}

.input {
  background: var(--bg-canvas);
  border: 1px solid var(--brand-copper);
  color: var(--text-primary);
  border-radius: var(--radius-sm);
  padding: var(--space-3) var(--space-4);
  
  &::placeholder {
    color: var(--text-muted);
  }
  
  &:focus {
    outline: none;
    border-color: var(--brand-gold);
    box-shadow: 0 0 0 2px color-mix(in oklab, var(--brand-gold) 30%, transparent);
  }
}
```

**Step 2: Add motion.css**

```css
:root {
  --duration-fast: 120ms;
  --duration-normal: 220ms;
  --duration-slow: 320ms;
  
  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
  --ease-in-out: cubic-bezier(0.65, 0, 0.35, 1);
  --ease-bounce: cubic-bezier(0.34, 1.56, 0.64, 1);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity var(--duration-normal) var(--ease-out);
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.slide-up-enter-active,
.slide-up-leave-active {
  transition: all var(--duration-normal) var(--ease-out);
}

.slide-up-enter-from,
.slide-up-leave-to {
  opacity: 0;
  transform: translateY(10px);
}

.card-flip-enter-active,
.card-flip-leave-active {
  transition: all var(--duration-slow) var(--ease-in-out);
}

.card-flip-enter-from {
  opacity: 0;
  transform: rotateY(90deg);
}

.card-flip-leave-to {
  opacity: 0;
  transform: rotateY(-90deg);
}

/* Breathing animation for active player */
@keyframes breathe {
  0%, 100% { box-shadow: 0 0 0 0 color-mix(in oklab, var(--brand-gold) 40%, transparent); }
  50% { box-shadow: 0 0 0 8px color-mix(in oklab, var(--brand-gold) 20%, transparent); }
}

.active-indicator {
  animation: breathe 2s ease-in-out infinite;
}

/* Chip float animation */
@keyframes chipFloat {
  0% { transform: translateY(0); }
  50% { transform: translateY(-4px); }
  100% { transform: translateY(0); }
}

.chip-change {
  animation: chipFloat var(--duration-fast) var(--ease-bounce);
}
```

---

### Task B2: Complete Base Components

**Files:**
- Modify: `frontend/src/components/base/BaseButton.vue`
- Create: `frontend/src/components/base/BaseInput.vue`
- Create: `frontend/src/components/base/BaseAvatar.vue`
- Create: `frontend/src/components/base/BaseBadge.vue`
- Create: `frontend/src/components/base/BaseCard.vue`

**Step 1: Complete BaseButton.vue**

```vue
<template>
  <button 
    :class="['base-btn', `base-btn--${variant}`, `base-btn--${size}`, { 'base-btn--loading': loading }]"
    :disabled="disabled || loading"
    @click="$emit('click', $event)"
  >
    <span v-if="loading" class="base-btn__spinner" />
    <slot />
  </button>
</template>

<script setup lang="ts">
defineProps<{
  variant?: 'primary' | 'secondary' | 'danger' | 'ghost'
  size?: 'sm' | 'md' | 'lg'
  loading?: boolean
  disabled?: boolean
}>()

defineEmits<{
  click: [event: MouseEvent]
}>()
</script>

<style lang="scss" scoped>
.base-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  font-family: var(--font-body);
  font-weight: 500;
  border-radius: var(--radius-sm);
  transition: all var(--duration-fast) var(--ease-out);
  cursor: pointer;
  
  &--sm { padding: var(--space-2) var(--space-3); font-size: var(--text-sm); }
  &--md { padding: var(--space-3) var(--space-5); font-size: var(--text-base); }
  &--lg { padding: var(--space-4) var(--space-6); font-size: var(--text-lg); }
  
  &--primary {
    background: var(--brand-wine);
    color: var(--text-primary);
    border: 1px solid var(--brand-gold);
    &:hover:not(:disabled) { filter: brightness(1.1); box-shadow: var(--shadow-button); }
  }
  
  &--secondary {
    background: transparent;
    color: var(--text-primary);
    border: 1px solid var(--brand-copper);
    &:hover:not(:disabled) { background: var(--bg-elevated); }
  }
  
  &--danger {
    background: var(--danger);
    color: var(--text-primary);
    border: none;
    &:hover:not(:disabled) { filter: brightness(1.1); }
  }
  
  &--ghost {
    background: transparent;
    color: var(--text-secondary);
    border: none;
    &:hover:not(:disabled) { color: var(--text-primary); background: var(--bg-elevated); }
  }
  
  &--loading { opacity: 0.7; cursor: wait; }
  &:disabled { opacity: 0.5; cursor: not-allowed; }
  
  &__spinner {
    width: 14px;
    height: 14px;
    border: 2px solid currentColor;
    border-top-color: transparent;
    border-radius: 50%;
    animation: spin 0.8s linear infinite;
  }
}

@keyframes spin { to { transform: rotate(360deg); } }
</style>
```

**Step 2: Complete BaseInput.vue**

```vue
<template>
  <div class="base-input" :class="{ 'base-input--error': error }">
    <label v-if="label" class="base-input__label">{{ label }}</label>
    <input
      :type="type"
      :value="modelValue"
      :placeholder="placeholder"
      :disabled="disabled"
      class="base-input__field"
      @input="$emit('update:modelValue', ($event.target as HTMLInputElement).value)"
      @blur="$emit('blur', $event)"
    />
    <span v-if="error" class="base-input__error">{{ error }}</span>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  modelValue: string
  type?: 'text' | 'email' | 'password' | 'number'
  label?: string
  placeholder?: string
  error?: string
  disabled?: boolean
}>()

defineEmits<{
  'update:modelValue': [value: string]
  'blur': [event: FocusEvent]
}>()
</script>

<style lang="scss" scoped>
.base-input {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  
  &__label {
    font-size: var(--text-sm);
    color: var(--text-secondary);
    font-weight: 500;
  }
  
  &__field {
    width: 100%;
    padding: var(--space-3) var(--space-4);
    background: var(--bg-canvas);
    border: 1px solid var(--brand-copper);
    border-radius: var(--radius-sm);
    color: var(--text-primary);
    font-size: var(--text-base);
    font-family: var(--font-body);
    transition: all var(--duration-fast) var(--ease-out);
    
    &::placeholder { color: var(--text-muted); }
    &:focus { outline: none; border-color: var(--brand-gold); box-shadow: 0 0 0 3px color-mix(in oklab, var(--brand-gold) 25%, transparent); }
    &:disabled { opacity: 0.5; cursor: not-allowed; }
  }
  
  &--error .base-input__field { border-color: var(--danger); }
  &__error { font-size: var(--text-xs); color: var(--danger); }
}
</style>
```

---

## Phase C: Database & Backend Infrastructure

### Task C1: Create All Database Models

**Files:**
- Create: `backend/app/models/user.py`
- Create: `backend/app/models/ai_character.py`
- Create: `backend/app/models/room.py`
- Create: `backend/app/models/game.py`
- Create: `backend/app/models/common.py`
- Create: `backend/app/db/base.py`

**Step 1: Create user.py**

```python
from sqlalchemy import Column, BigInteger, String, Integer, Boolean, DateTime, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base

class User(Base):
    __tablename__ = "users"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(50), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    avatar_file_id = Column(BigInteger, ForeignKey("files.id"), nullable=True)
    bio = Column(String(255), nullable=True)
    rating = Column(Integer, nullable=False, default=1200)
    chips = Column(BigInteger, nullable=False, default=10000)
    total_games = Column(Integer, nullable=False, default=0)
    total_hands = Column(Integer, nullable=False, default=0)
    wins = Column(Integer, nullable=False, default=0)
    top1_count = Column(Integer, nullable=False, default=0)
    max_single_win = Column(BigInteger, nullable=False, default=0)
    current_streak = Column(Integer, nullable=False, default=0)
    best_streak = Column(Integer, nullable=False, default=0)
    preferred_character_id = Column(BigInteger, nullable=True)
    email_verified = Column(Boolean, nullable=False, default=False)
    status = Column(Integer, nullable=False, default=1)  # 1=normal, 2=frozen, 3=banned
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    room_ownerships = relationship("Room", back_populates="owner")
    
    __table_args__ = (
        Index("ix_users_email_status", "email", "status"),
    )

class UserSession(Base):
    __tablename__ = "user_sessions"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    refresh_token_hash = Column(String(255), nullable=False)
    device_id = Column(String(100), nullable=True)
    ip_address = Column(String(64), nullable=True)
    user_agent = Column(String(500), nullable=True)
    expired_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    user = relationship("User", back_populates="sessions")

class File(Base):
    __tablename__ = "files"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    owner_user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    file_type = Column(String(20), nullable=False)  # avatar, portrait, etc.
    bucket = Column(String(50), nullable=False)
    storage_path = Column(String(255), nullable=False)
    filename = Column(String(255), nullable=False)
    mime_type = Column(String(100), nullable=False)
    size = Column(BigInteger, nullable=False)
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    sha256 = Column(String(64), nullable=True)
    url = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
```

**Step 2: Create room.py**

```python
from sqlalchemy import Column, BigInteger, String, Integer, Boolean, DateTime, ForeignKey, Index, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base

class Room(Base):
    __tablename__ = "rooms"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    room_code = Column(String(12), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    owner_user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    room_type = Column(String(20), nullable=False)  # casual, ranked
    max_players = Column(Integer, nullable=False)
    min_players_to_start = Column(Integer, nullable=False, default=2)
    small_blind = Column(Integer, nullable=False)
    big_blind = Column(Integer, nullable=False)
    initial_stack = Column(Integer, nullable=False)
    turn_time_limit_sec = Column(Integer, nullable=False, default=20)
    allow_mid_join = Column(Boolean, nullable=False, default=False)
    is_public = Column(Boolean, nullable=False, default=True)
    password_hash = Column(String(255), nullable=True)
    status = Column(String(20), nullable=False, default="waiting")  # waiting, starting, playing, settling, closed
    current_game_id = Column(BigInteger, nullable=True)
    version = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    closed_at = Column(DateTime(timezone=True), nullable=True)
    
    owner = relationship("User", back_populates="room_ownerships")
    players = relationship("RoomPlayer", back_populates="room", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("ix_rooms_owner_status", "owner_user_id", "status"),
    )

class RoomPlayer(Base):
    __tablename__ = "room_players"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    room_id = Column(BigInteger, ForeignKey("rooms.id"), nullable=False)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    ai_character_id = Column(BigInteger, ForeignKey("ai_characters.id"), nullable=True)
    seat_no = Column(Integer, nullable=False)
    display_name = Column(String(50), nullable=False)
    display_avatar_file_id = Column(BigInteger, nullable=True)
    is_owner = Column(Boolean, nullable=False, default=False)
    is_ready = Column(Boolean, nullable=False, default=False)
    join_source = Column(String(20), nullable=False, default="manual")  # manual, invite, owner_add_ai
    joined_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    left_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), nullable=False, default="active")  # active, left, kicked
    
    room = relationship("Room", back_populates="players")
    user = relationship("User")
    ai_character = relationship("AICharacter")
    
    __table_args__ = (
        Index("ix_room_players_room_seat", "room_id", "seat_no"),
    )
```

**Step 3: Create game.py**

```python
from sqlalchemy import Column, BigInteger, String, Integer, DateTime, ForeignKey, Index, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base

class Game(Base):
    __tablename__ = "games"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    room_id = Column(BigInteger, ForeignKey("rooms.id"), nullable=False)
    hand_no = Column(Integer, nullable=False)
    dealer_seat_no = Column(Integer, nullable=False)
    small_blind = Column(Integer, nullable=False)
    big_blind = Column(Integer, nullable=False)
    ante = Column(Integer, nullable=False, default=0)
    phase = Column(String(20), nullable=False, default="preflop")  # preflop, flop, turn, river, showdown, settled
    deck_seed = Column(String(100), nullable=True)
    pot_amount = Column(BigInteger, nullable=False, default=0)
    main_pot_amount = Column(BigInteger, nullable=False, default=0)
    side_pots = Column(JSON, nullable=False, default=[])
    board_cards = Column(JSON, nullable=False, default=[])
    burn_cards = Column(JSON, nullable=False, default=[])
    current_bet_amount = Column(BigInteger, nullable=False, default=0)
    action_seat_no = Column(Integer, nullable=True)
    action_deadline_at = Column(DateTime(timezone=True), nullable=True)
    state_snapshot = Column(JSON, nullable=False, default={})
    started_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    ended_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), nullable=False, default="running")  # running, settled, aborted
    
    players = relationship("GamePlayer", back_populates="game", cascade="all, delete-orphan")
    actions = relationship("GameAction", back_populates="game", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index("ix_games_room_id", "room_id"),
    )

class GamePlayer(Base):
    __tablename__ = "game_players"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    game_id = Column(BigInteger, ForeignKey("games.id"), nullable=False)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    ai_character_id = Column(BigInteger, ForeignKey("ai_characters.id"), nullable=True)
    seat_no = Column(Integer, nullable=False)
    hole_cards = Column(JSON, nullable=False, default=[])
    stack_before = Column(BigInteger, nullable=False)
    stack_after = Column(BigInteger, nullable=True)
    current_round_bet = Column(BigInteger, nullable=False, default=0)
    total_bet_amount = Column(BigInteger, nullable=False, default=0)
    is_folded = Column(Boolean, nullable=False, default=False)
    is_all_in = Column(Boolean, nullable=False, default=False)
    is_eliminated = Column(Boolean, nullable=False, default=False)
    showdown_cards = Column(JSON, nullable=False, default=[])
    hand_rank = Column(String(50), nullable=True)
    hand_score = Column(BigInteger, nullable=True)
    finish_place = Column(Integer, nullable=True)
    result = Column(String(20), nullable=True)
    profit_amount = Column(BigInteger, nullable=False, default=0)
    
    game = relationship("Game", back_populates="players")
    
    __table_args__ = (
        Index("ix_game_players_game_seat", "game_id", "seat_no"),
    )

class GameAction(Base):
    __tablename__ = "game_actions"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    game_id = Column(BigInteger, ForeignKey("games.id"), nullable=False)
    seat_no = Column(Integer, nullable=False)
    actor_type = Column(String(10), nullable=False)  # human, ai
    action_type = Column(String(20), nullable=False)  # fold, check, call, bet, raise, all_in
    phase = Column(String(20), nullable=False)
    amount = Column(BigInteger, nullable=False, default=0)
    action_no = Column(Integer, nullable=False)
    request_id = Column(String(64), nullable=True)
    action_time = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    extra = Column(JSON, nullable=False, default={})
    
    game = relationship("Game", back_populates="actions")
    
    __table_args__ = (
        Index("ix_game_actions_game_no", "game_id", "action_no"),
    )

class GameResult(Base):
    __tablename__ = "game_results"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    game_id = Column(BigInteger, ForeignKey("games.id"), nullable=False)
    seat_no = Column(Integer, nullable=False)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=True)
    ai_character_id = Column(BigInteger, ForeignKey("ai_characters.id"), nullable=True)
    rank_place = Column(Integer, nullable=False)
    win_chips = Column(BigInteger, nullable=False, default=0)
    lose_chips = Column(BigInteger, nullable=False, default=0)
    rating_change = Column(Integer, nullable=False, default=0)
    settlement_detail = Column(JSON, nullable=False, default={})
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
```

**Step 4: Create ai_character.py**

```python
from sqlalchemy import Column, BigInteger, String, Integer, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.db.base import Base

class AICharacter(Base):
    __tablename__ = "ai_characters"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(50), nullable=False)
    avatar_file_id = Column(BigInteger, ForeignKey("files.id"), nullable=True)
    portrait_file_id = Column(BigInteger, ForeignKey("files.id"), nullable=True)
    title = Column(String(100), nullable=True)
    rarity = Column(String(20), nullable=False, default="normal")  # normal, rare, epic, legendary
    description = Column(Text, nullable=True)
    world_view = Column(String(100), nullable=True)
    personality_tags = Column(JSON, nullable=False, default=[])
    speech_style = Column(JSON, nullable=False, default={})
    strategy_profile = Column(JSON, nullable=False, default={})  # aggression, bluff_rate, risk_tolerance, etc.
    rating = Column(Integer, nullable=False, default=1200)
    chips = Column(BigInteger, nullable=False, default=10000)
    total_games = Column(Integer, nullable=False, default=0)
    wins = Column(Integer, nullable=False, default=0)
    difficulty = Column(Integer, nullable=False, default=1)  # 1-5
    enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    
    dialogues = relationship("AIDialogue", back_populates="character")

class AIDialogue(Base):
    __tablename__ = "ai_dialogues"
    
    id = Column(BigInteger, primary_key=True, autoincrement=True)
    ai_character_id = Column(BigInteger, ForeignKey("ai_characters.id"), nullable=False)
    scene = Column(String(50), nullable=False)  # room_join, game_start, strong_hand, raise, bluff, lose, win
    mood = Column(String(30), nullable=True)
    content = Column(String(255), nullable=False)
    weight = Column(Integer, nullable=False, default=1)
    enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    
    character = relationship("AICharacter", back_populates="dialogues")
```

---

### Task C2: Create Alembic Migrations

**Step 1: Create initial migration**

Run: `cd backend && alembic revision --autogenerate -m "initial schema"`
Expected: Migration file created in alembic/versions/

**Step 2: Apply migration**

Run: `cd backend && alembic upgrade head`
Expected: All tables created successfully

**Step 3: Verify tables**

Run: `cd backend && python -c "from app.db.session import engine; from sqlalchemy import inspect; print([t['name'] for t in inspect(engine).get_table_names()])"`
Expected: List of all created tables

---

## Phase D: User System

### Task D1: Authentication API

**Files:**
- Create: `backend/app/schemas/auth.py`
- Create: `backend/app/services/auth_service.py`
- Create: `backend/app/api/auth.py`

**Step 1: Create auth schemas**

```python
# app/schemas/auth.py
from pydantic import BaseModel, EmailStr, Field
from typing import Optional

class EmailCodeSend(BaseModel):
    email: EmailStr

class EmailCodeVerify(BaseModel):
    email: EmailStr
    code: str = Field(..., min_length=6, max_length=6)

class UserRegister(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=100)
    code: str = Field(..., min_length=6, max_length=6)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class RefreshTokenRequest(BaseModel):
    refresh_token: str
```

**Step 2: Create auth service**

```python
# app/services/auth_service.py
from datetime import datetime, timedelta
from typing import Optional
import random
import hashlib
from jose import jwt
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User, UserSession, EmailVerification
from app.core.config import settings
from app.core.exceptions import AuthException, ValidationException

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    def hash_password(self, password: str) -> str:
        return pwd_context.hash(password)
    
    def verify_password(self, password: str, hashed: str) -> bool:
        return pwd_context.verify(password, hashed)
    
    def create_access_token(self, user_id: int) -> str:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        payload = {"sub": str(user_id), "exp": expire, "type": "access"}
        return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    
    def create_refresh_token(self, user_id: int) -> str:
        expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        payload = {"sub": str(user_id), "exp": expire, "type": "refresh"}
        return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    
    async def send_email_code(self, email: str, purpose: str = "register") -> str:
        code = str(random.randint(100000, 999999))
        # Store verification code in DB
        verification = EmailVerification(
            email=email,
            code=code,
            purpose=purpose,
            expired_at=datetime.utcnow() + timedelta(minutes=5)
        )
        self.db.add(verification)
        await self.db.commit()
        # TODO: Send actual email in production
        print(f"Email code for {email}: {code}")  # Debug only
        return code
    
    async def verify_email_code(self, email: str, code: str, purpose: str) -> bool:
        result = await self.db.execute(
            select(EmailVerification)
            .where(
                EmailVerification.email == email,
                EmailVerification.code == code,
                EmailVerification.purpose == purpose,
                EmailVerification.expired_at > datetime.utcnow(),
                EmailVerification.used_at == None
            )
            .order_by(EmailVerification.created_at.desc())
            .limit(1)
        )
        verification = result.scalar_one_or_none()
        if not verification:
            return False
        verification.used_at = datetime.utcnow()
        await self.db.commit()
        return True
    
    async def register(self, email: str, username: str, password: str, code: str) -> User:
        # Verify code
        if not await self.verify_email_code(email, code, "register"):
            raise ValidationException("Invalid or expired verification code")
        
        # Check if user exists
        result = await self.db.execute(
            select(User).where((User.email == email) | (User.username == username))
        )
        if result.scalar_one_or_none():
            raise ValidationException("Email or username already registered")
        
        # Create user
        user = User(
            email=email,
            username=username,
            password_hash=self.hash_password(password),
            rating=1200,
            chips=10000,
            email_verified=True  # Mark as verified since we just verified
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    async def login(self, email: str, password: str) -> tuple[User, str, str]:
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if not user or not self.verify_password(password, user.password_hash):
            raise AuthException("Invalid email or password")
        
        if user.status != 1:
            raise AuthException("Account is disabled")
        
        access_token = self.create_access_token(user.id)
        refresh_token = self.create_refresh_token(user.id)
        return user, access_token, refresh_token
```

**Step 3: Create auth API routes**

```python
# app/api/auth.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_db
from app.schemas.auth import (
    EmailCodeSend, UserRegister, UserLogin, TokenResponse, RefreshTokenRequest
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/send-code")
async def send_email_code(payload: EmailCodeSend, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    await service.send_email_code(payload.email, "register")
    return {"message": "Verification code sent"}

@router.post("/register", response_model=TokenResponse)
async def register(payload: UserRegister, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    user = await service.register(payload.email, payload.username, payload.password, payload.code)
    token = service.create_access_token(user.id)
    refresh = service.create_refresh_token(user.id)
    return TokenResponse(access_token=token, refresh_token=refresh)

@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    user, access_token, refresh_token = await service.login(payload.email, payload.password)
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)

@router.post("/refresh")
async def refresh_token(payload: RefreshTokenRequest, db: AsyncSession = Depends(get_db)):
    # TODO: Implement refresh token validation
    return {"access_token": payload.refresh_token}
```

---

### Task D2: User API

**Files:**
- Create: `backend/app/schemas/user.py`
- Create: `backend/app/services/user_service.py`
- Create: `backend/app/api/users.py`

**Step 1: Create user schemas**

```python
# app/schemas/user.py
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    email: str
    username: str

class UserProfile(UserBase):
    id: int
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    rating: int
    chips: int
    total_games: int
    wins: int
    win_rate: float = 0.0
    created_at: datetime
    
    class Config:
        from_attributes = True

class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    bio: Optional[str] = Field(None, max_length=255)

class AvatarUpload(BaseModel):
    file_id: int
```

**Step 2: Create user service**

```python
# app/services/user_service.py
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.user import User, File

class UserService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def get_by_id(self, user_id: int) -> Optional[User]:
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
    
    async def get_profile(self, user_id: int) -> dict:
        user = await self.get_by_id(user_id)
        if not user:
            return None
        
        avatar_url = None
        if user.avatar_file_id:
            result = await self.db.execute(select(File).where(File.id == user.avatar_file_id))
            file = result.scalar_one_or_none()
            if file:
                avatar_url = file.url
        
        win_rate = (user.wins / user.total_games * 100) if user.total_games > 0 else 0.0
        
        return {
            "id": user.id,
            "email": user.email,
            "username": user.username,
            "avatar_url": avatar_url,
            "bio": user.bio,
            "rating": user.rating,
            "chips": user.chips,
            "total_games": user.total_games,
            "wins": user.wins,
            "win_rate": round(win_rate, 1),
            "created_at": user.created_at
        }
    
    async def update_profile(self, user_id: int, username: Optional[str] = None, bio: Optional[str] = None) -> User:
        user = await self.get_by_id(user_id)
        if not user:
            raise ValueError("User not found")
        
        if username:
            user.username = username
        if bio is not None:
            user.bio = bio
        
        await self.db.commit()
        await self.db.refresh(user)
        return user
    
    async def update_avatar(self, user_id: int, file_id: int) -> User:
        user = await self.get_by_id(user_id)
        if not user:
            raise ValueError("User not found")
        
        user.avatar_file_id = file_id
        await self.db.commit()
        await self.db.refresh(user)
        return user
```

---

## Phase E: Room & Lobby System

### Task E1: Room API & Service

**Files:**
- Create: `backend/app/schemas/room.py`
- Create: `backend/app/services/room_service.py`
- Create: `backend/app/api/rooms.py`

**Step 1: Create room schemas**

```python
# app/schemas/room.py
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class RoomCreate(BaseModel):
    name: str = Field(..., max_length=100)
    room_type: str = Field(default="casual", pattern="^(casual|ranked)$")
    max_players: int = Field(default=6, ge=2, le=8)
    small_blind: int = Field(default=10, ge=1)
    big_blind: int = Field(default=20, ge=1)
    initial_stack: int = Field(default=1000, ge=100)
    turn_time_limit_sec: int = Field(default=20, ge=5, le=60)
    allow_mid_join: bool = False
    is_public: bool = True
    password: Optional[str] = None

class RoomJoin(BaseModel):
    room_code: str
    password: Optional[str] = None

class RoomResponse(BaseModel):
    id: int
    room_code: str
    name: str
    room_type: str
    max_players: int
    small_blind: int
    big_blind: int
    initial_stack: int
    status: str
    player_count: int
    created_at: datetime

class RoomDetailResponse(RoomResponse):
    players: List["PlayerResponse"]
    is_owner: bool
    your_seat_no: Optional[int]

class PlayerResponse(BaseModel):
    seat_no: int
    display_name: str
    avatar_url: Optional[str]
    is_owner: bool
    is_ready: bool
    is_ai: bool
    ai_id: Optional[int]
    status: str

class AddAIRequest(BaseModel):
    ai_character_id: int
    seat_no: Optional[int] = None
```

**Step 2: Create room service**

```python
# app/services/room_service.py
import uuid
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from app.models.room import Room, RoomPlayer
from app.models.user import User
from app.models.ai_character import AICharacter
from app.core.exceptions import RoomException

class RoomService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    def _generate_room_code(self) -> str:
        return str(uuid.uuid4())[:8].upper()
    
    async def create_room(self, user_id: int, data: dict) -> Room:
        room_code = self._generate_room_code()
        while True:
            result = await self.db.execute(
                select(Room).where(Room.room_code == room_code)
            )
            if not result.scalar_one_or_none():
                break
            room_code = self._generate_room_code()
        
        room = Room(
            room_code=room_code,
            name=data["name"],
            owner_user_id=user_id,
            room_type=data.get("room_type", "casual"),
            max_players=data.get("max_players", 6),
            small_blind=data.get("small_blind", 10),
            big_blind=data.get("big_blind", 20),
            initial_stack=data.get("initial_stack", 1000),
            turn_time_limit_sec=data.get("turn_time_limit_sec", 20),
            allow_mid_join=data.get("allow_mid_join", False),
            is_public=data.get("is_public", True),
            status="waiting"
        )
        self.db.add(room)
        await self.db.flush()
        
        # Add owner as first player
        player = RoomPlayer(
            room_id=room.id,
            user_id=user_id,
            seat_no=1,
            display_name="",  # Will be updated
            is_owner=True,
            is_ready=False,
            join_source="manual"
        )
        self.db.add(player)
        await self.db.commit()
        await self.db.refresh(room)
        return room
    
    async def get_room(self, room_id: int) -> Optional[Room]:
        result = await self.db.execute(select(Room).where(Room.id == room_id))
        return result.scalar_one_or_none()
    
    async def get_room_by_code(self, room_code: str) -> Optional[Room]:
        result = await self.db.execute(select(Room).where(Room.room_code == room_code))
        return result.scalar_one_or_none()
    
    async def join_room(self, user_id: int, room_code: str, password: Optional[str] = None) -> tuple[Room, RoomPlayer]:
        room = await self.get_room_by_code(room_code)
        if not room:
            raise RoomException("ROOM_40401", "Room not found")
        
        if room.status != "waiting":
            raise RoomException("ROOM_40902", "Room already started")
        
        if room.max_players <= len(room.players):
            raise RoomException("ROOM_40901", "Room is full")
        
        # Find empty seat
        occupied_seats = {p.seat_no for p in room.players if p.status == "active"}
        for i in range(1, room.max_players + 1):
            if i not in occupied_seats:
                seat_no = i
                break
        
        # Get user info
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        
        player = RoomPlayer(
            room_id=room.id,
            user_id=user_id,
            seat_no=seat_no,
            display_name=user.username if user else "Unknown",
            is_owner=False,
            is_ready=False,
            join_source="manual"
        )
        self.db.add(player)
        room.version += 1
        await self.db.commit()
        await self.db.refresh(room)
        return room, player
    
    async def add_ai(self, owner_user_id: int, room_id: int, ai_character_id: int, seat_no: Optional[int] = None) -> RoomPlayer:
        room = await self.get_room(room_id)
        if not room:
            raise RoomException("ROOM_40401", "Room not found")
        
        if room.owner_user_id != owner_user_id:
            raise RoomException("ROOM_40301", "Only owner can add AI")
        
        ai_char = await self.db.execute(
            select(AICharacter).where(AICharacter.id == ai_character_id, AICharacter.enabled == True)
        )
        ai_char = ai_char.scalar_one_or_none()
        if not ai_char:
            raise RoomException("ROOM_40402", "AI character not found")
        
        occupied_seats = {p.seat_no for p in room.players if p.status == "active"}
        if seat_no is None:
            for i in range(1, room.max_players + 1):
                if i not in occupied_seats:
                    seat_no = i
                    break
        elif seat_no in occupied_seats:
            raise RoomException("ROOM_40903", "Seat already occupied")
        
        player = RoomPlayer(
            room_id=room.id,
            ai_character_id=ai_character_id,
            seat_no=seat_no,
            display_name=ai_char.name,
            is_owner=False,
            is_ready=True,  # AI is always ready
            join_source="owner_add_ai"
        )
        self.db.add(player)
        room.version += 1
        await self.db.commit()
        return player
    
    async def toggle_ready(self, user_id: int, room_id: int) -> RoomPlayer:
        room = await self.get_room(room_id)
        if not room:
            raise RoomException("ROOM_40401", "Room not found")
        
        player = None
        for p in room.players:
            if p.user_id == user_id and p.status == "active":
                player = p
                break
        
        if not player:
            raise RoomException("ROOM_40403", "Player not in room")
        
        player.is_ready = not player.is_ready
        room.version += 1
        await self.db.commit()
        await self.db.refresh(player)
        return player
    
    async def leave_room(self, user_id: int, room_id: int):
        room = await self.get_room(room_id)
        if not room:
            raise RoomException("ROOM_40401", "Room not found")
        
        for p in room.players:
            if p.user_id == user_id and p.status == "active":
                p.status = "left"
                p.left_at = datetime.utcnow()
                break
        
        room.version += 1
        await self.db.commit()
    
    async def get_public_rooms(self, limit: int = 20, offset: int = 0) -> List[Room]:
        result = await self.db.execute(
            select(Room)
            .where(Room.status == "waiting", Room.is_public == True)
            .order_by(Room.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())
```

---

## Phase F: Game Engine

### Task F1: Texas Hold'em Engine

**Files:**
- Create: `backend/app/engine/card.py`
- Create: `backend/app/engine/deck.py`
- Create: `backend/app/engine/hand_rank.py`
- Create: `backend/app/engine/evaluator.py`
- Create: `backend/app/engine/action_validator.py`
- Create: `backend/app/engine/side_pot.py`
- Create: `backend/app/engine/state_machine.py`
- Create: `backend/app/engine/settlement.py`

**Step 1: Create card.py**

```python
# app/engine/card.py
from enum import Enum
from typing import Tuple
import random

class Suit(Enum):
    SPADES = "s"
    HEARTS = "h"
    DIAMONDS = "d"
    CLUBS = "c"
    
    @classmethod
    def from_char(cls, char: str) -> "Suit":
        return {s.value: s for s in cls}[char.lower()]

class Rank(Enum):
    TWO = (2, "2")
    THREE = (3, "3")
    FOUR = (4, "4")
    FIVE = (5, "5")
    SIX = (6, "6")
    SEVEN = (7, "7")
    EIGHT = (8, "8")
    NINE = (9, "9")
    TEN = (10, "T")
    JACK = (11, "J")
    QUEEN = (12, "Q")
    KING = (13, "K")
    ACE = (14, "A")
    
    @classmethod
    def from_char(cls, char: str) -> "Rank":
        char = char.upper()
        return {r.value[1]: r for r in cls}[char]
    
    @property
    def value_int(self) -> int:
        return self.value[0]

class Card:
    def __init__(self, rank: Rank, suit: Suit):
        self.rank = rank
        self.suit = suit
    
    @classmethod
    def from_string(cls, card_str: str) -> "Card":
        """Parse card from string like 'Ah', 'Kd', '10s'"""
        if len(card_str) == 2:
            rank_char, suit_char = card_str[0], card_str[1]
        else:  # 10s format
            rank_char, suit_char = card_str[:2], card_str[2]
        return cls(Rank.from_char(rank_char), Suit.from_char(suit_char))
    
    @property
    def code(self) -> str:
        return f"{self.rank.value[1]}{self.suit.value}"
    
    def __repr__(self) -> str:
        return self.code
    
    def __eq__(self, other: "Card") -> bool:
        return self.rank == other.rank and self.suit == other.suit
    
    def __hash__(self) -> int:
        return hash((self.rank, self.suit))
```

**Step 2: Create deck.py**

```python
# app/engine/deck.py
import random
from typing import List
from .card import Card, Rank, Suit

class Deck:
    def __init__(self, seed: int = None):
        self.seed = seed
        self._rng = random.Random(seed)
        self._cards: List[Card] = []
        self._burned: List[Card] = []
        self._reset()
    
    def _reset(self):
        self._cards = [
            Card(rank, suit)
            for suit in Suit
            for rank in Rank
        ]
        self._burned = []
        if self.seed is None:
            self._rng.shuffle(self._cards)
        else:
            self._rng.shuffle(self._cards)
    
    def draw(self, count: int = 1) -> List[Card]:
        """Draw cards from the deck"""
        if count > len(self._cards):
            raise ValueError("Not enough cards in deck")
        drawn = self._cards[:count]
        self._cards = self._cards[count:]
        return drawn
    
    def burn(self) -> Card:
        """Burn a card (remove from deck without using)"""
        card = self._cards.pop(0)
        self._burned.append(card)
        return card
    
    @property
    def remaining(self) -> int:
        return len(self._cards)
```

**Step 3: Create hand_rank.py**

```python
# app/engine/hand_rank.py
from typing import List, Tuple, Optional
from .card import Card, Rank

# Hand rankings (lower is better in poker)
HAND_RANK_NAMES = {
    0: "HIGH_CARD",
    1: "ONE_PAIR",
    2: "TWO_PAIR",
    3: "THREE_OF_A_KIND",
    4: "STRAIGHT",
    5: "FLUSH",
    6: "FULL_HOUSE",
    7: "FOUR_OF_A_KIND",
    8: "STRAIGHT_FLUSH",
    9: "ROYAL_FLUSH"
}

def get_rank_value(rank: Rank) -> int:
    return rank.value_int

def is_flush(cards: List[Card]) -> bool:
    if len(cards) < 5:
        return False
    suits = [c.suit for c in cards]
    return len(set(suits)) == 1

def is_straight(cards: List[Card]) -> Tuple[bool, Optional[int]]:
    """Check if cards form a straight. Returns (is_straight, high_card_value)"""
    if len(cards) < 5:
        return False, None
    
    values = sorted(set(get_rank_value(c) for c in cards))
    if len(values) < 5:
        return False, None
    
    # Check for A-2-3-4-5 (wheel)
    if values == [2, 3, 4, 5, 14]:
        return True, 5  # Ace plays low
    
    # Normal straight
    for i in range(len(values) - 4):
        if values[i:i+5] == list(range(values[i], values[i] + 5)):
            return True, values[i+4]
    
    return False, None

def evaluate_hand(hole_cards: List[Card], board_cards: List[Card]) -> Tuple[int, List[int]]:
    """
    Evaluate best 5-card hand from hole cards + board.
    Returns (hand_rank, tiebreaker_values) where lower hand_rank is better.
    """
    all_cards = hole_cards + board_cards
    if len(all_cards) < 5:
        raise ValueError("Need at least 5 cards to evaluate")
    
    # Find the best 5-card combination
    best_hand = None
    best_score = None
    
    # Generate all 5-card combinations from available cards
    from itertools import combinations
    
    for combo in combinations(all_cards, 5):
        combo_list = list(combo)
        score = _evaluate_five_cards(combo_list)
        
        if best_score is None or _compare_scores(score, best_score) > 0:
            best_score = score
            best_hand = combo_list
    
    return best_score

def _evaluate_five_cards(cards: List[Card]) -> Tuple[int, List[int]]:
    """Evaluate a specific 5-card hand. Returns (rank, tiebreakers)"""
    values = [get_rank_value(c) for c in cards]
    suits = [c.suit for c in cards]
    
    # Count ranks
    from collections import Counter
    value_counts = Counter(values)
    sorted_counts = sorted(value_counts.values(), reverse=True)
    unique_values = sorted(value_counts.keys(), key=lambda v: (value_counts[v], v), reverse=True)
    
    is_flush_result = is_flush(cards)
    is_straight_result, high_card = is_straight(cards)
    
    # Royal flush
    if is_flush_result and is_straight_result and high_card == 14:
        return (0, [14])  # Royal flush
    
    # Straight flush
    if is_flush_result and is_straight_result:
        return (8, [high_card])  # Straight flush
    
    # Four of a kind
    if sorted_counts[0] == 4:
        quad_value = [v for v in unique_values if value_counts[v] == 4][0]
        kicker = max(v for v in unique_values if v != quad_value)
        return (7, [quad_value, kicker])
    
    # Full house
    if sorted_counts[0] == 3 and sorted_counts[1] == 2:
        trip_value = [v for v in unique_values if value_counts[v] == 3][0]
        pair_value = [v for v in unique_values if value_counts[v] == 2][0]
        return (6, [trip_value, pair_value])
    
    # Flush
    if is_flush_result:
        sorted_values = sorted(values, reverse=True)
        return (5, sorted_values)
    
    # Straight
    if is_straight_result:
        return (4, [high_card])
    
    # Three of a kind
    if sorted_counts[0] == 3:
        trip_value = [v for v in unique_values if value_counts[v] == 3][0]
        kickers = sorted([v for v in unique_values if v != trip_value], reverse=True)[:2]
        return (3, [trip_value] + kickers)
    
    # Two pair
    if sorted_counts[0] == 2 and sorted_counts[1] == 2:
        pairs = sorted([v for v in unique_values if value_counts[v] == 2], reverse=True)
        kicker = max(v for v in unique_values if v not in pairs)
        return (2, pairs + [kicker])
    
    # One pair
    if sorted_counts[0] == 2:
        pair_value = [v for v in unique_values if value_counts[v] == 2][0]
        kickers = sorted([v for v in unique_values if v != pair_value], reverse=True)[:3]
        return (1, [pair_value] + kickers)
    
    # High card
    sorted_values = sorted(values, reverse=True)
    return (0, sorted_values[:5])

def _compare_scores(a: Tuple[int, List[int]], b: Tuple[int, List[int]]) -> int:
    """Compare two hand scores. Returns 1 if a > b, -1 if a < b, 0 if equal"""
    if a[0] != b[0]:
        return -1 if a[0] < b[0] else 1
    
    for i in range(len(a[1])):
        if i >= len(b[1]):
            return 1
        if a[1][i] != b[1][i]:
            return -1 if a[1][i] < b[1][i] else 1
    
    return 0
```

**Step 4: Create state_machine.py**

```python
# app/engine/state_machine.py
from enum import Enum
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass, field
from .deck import Deck
from .card import Card
from .hand_rank import evaluate_hand

class GamePhase(Enum):
    INIT = "init"
    PREFLOP = "preflop"
    FLOP = "flop"
    TURN = "turn"
    RIVER = "river"
    SHOWDOWN = "showdown"
    SETTLED = "settled"

class ActionType(Enum):
    FOLD = "fold"
    CHECK = "check"
    CALL = "call"
    BET = "bet"
    RAISE = "raise"
    ALL_IN = "all_in"

@dataclass
class PlayerState:
    seat_no: int
    hole_cards: List[Card] = field(default_factory=list)
    stack: int = 0
    current_bet: int = 0
    total_bet: int = 0
    is_folded: bool = False
    is_all_in: bool = False
    is_active: bool = True  # Not folded, not all-in, still in game
    
    @property
    def can_act(self) -> bool:
        return self.is_active and not self.is_folded and not self.is_all_in

@dataclass
class GameState:
    room_id: int
    hand_no: int
    dealer_seat_no: int
    small_blind: int
    big_blind: int
    phase: GamePhase = GamePhase.INIT
    deck: Optional[Deck] = None
    board_cards: List[Card] = field(default_factory=list)
    burn_cards: List[Card] = field(default_factory=list)
    players: Dict[int, PlayerState] = field(default_factory=dict)
    pot_amount: int = 0
    main_pot: int = 0
    side_pots: List[int] = field(default_factory=list)
    current_bet: int = 0
    action_seat_no: Optional[int] = None
    players_in_order: List[int] = field(default_factory=list)
    action_index: int = 0
    
    @property
    def active_players(self) -> List[int]:
        return [s for s, p in self.players.items() if p.is_active and not p.is_folded]
    
    @property
    def betting_players(self) -> List[int]:
        return [s for s, p in self.players.items() if p.can_act]

class GameStateMachine:
    def __init__(self, room_id: int, hand_no: int, dealer_seat_no: int, 
                 small_blind: int, big_blind: int, player_stacks: Dict[int, int]):
        self.state = GameState(
            room_id=room_id,
            hand_no=hand_no,
            dealer_seat_no=dealer_seat_no,
            small_blind=small_blind,
            big_blind=big_blind
        )
        
        # Initialize players
        for seat_no, stack in player_stacks.items():
            self.state.players[seat_no] = PlayerState(seat_no=seat_no, stack=stack)
        
        self.deck = Deck()
        self.state.deck = self.deck
        
        # Set up player order (clockwise from dealer)
        self._setup_player_order()
    
    def _setup_player_order(self):
        """Set up player order for betting rounds"""
        seats = sorted(self.state.players.keys())
        if not seats:
            return
        
        # Rotate so dealer is first, then clockwise
        dealer_idx = seats.index(self.state.dealer_seat_no)
        rotated = seats[dealer_idx:] + seats[:dealer_idx]
        self.state.players_in_order = rotated
    
    def start_hand(self):
        """Start a new hand - deal cards and set up blinds"""
        self.state.phase = GamePhase.PREFLOP
        self.state.board_cards = []
        self.state.burn_cards = []
        self.state.current_bet = 0
        self.state.pot_amount = 0
        self.state.main_pot = 0
        self.state.side_pots = []
        
        # Reset player states
        for player in self.state.players.values():
            player.current_bet = 0
            player.is_folded = False
            player.is_all_in = False
            player.is_active = True
            player.hole_cards = []
            player.total_bet = 0
        
        # Deal hole cards (2 cards each)
        for seat_no in self.state.players_in_order:
            cards = self.deck.draw(2)
            self.state.players[seat_no].hole_cards = cards
        
        # Post blinds
        self._post_blinds()
        
        # Set first action
        self._set_first_actor()
    
    def _post_blinds(self):
        """Post small blind and big blind"""
        seats = self.state.players_in_order
        
        # Small blind
        sb_seat = seats[0] if len(seats) > 0 else None
        if sb_seat is not None:
            sb_amount = min(self.state.small_blind, self.state.players[sb_seat].stack)
            self.state.players[sb_seat].stack -= sb_amount
            self.state.players[sb_seat].current_bet = sb_amount
            self.state.players[sb_seat].total_bet = sb_amount
        
        # Big blind
        bb_seat = seats[1] if len(seats) > 1 else None
        if bb_seat is not None:
            bb_amount = min(self.state.big_blind, self.state.players[bb_seat].stack)
            self.state.players[bb_seat].stack -= bb_amount
            self.state.players[bb_seat].current_bet = bb_amount
            self.state.players[bb_seat].total_bet = bb_amount
        
        self.state.current_bet = self.state.big_blind
        self.state.pot_amount = sb_amount + bb_amount
        self.state.main_pot = self.state.pot_amount
    
    def _set_first_actor(self):
        """Set the first actor after big blind"""
        seats = self.state.players_in_order
        # First actor is 3rd position from dealer (or first available)
        for seat in seats[2:]:
            if self.state.players[seat].can_act:
                self.state.action_seat_no = seat
                return
        # If only 2 players, first actor is SB
        for seat in seats:
            if self.state.players[seat].can_act:
                self.state.action_seat_no = seat
                return
    
    def get_legal_actions(self, seat_no: int) -> List[ActionType]:
        """Get legal actions for a player"""
        player = self.state.players.get(seat_no)
        if not player or not player.can_act:
            return []
        if self.state.action_seat_no != seat_no:
            return []
        
        actions = []
        to_call = self.state.current_bet - player.current_bet
        
        if to_call == 0:
            actions.extend([ActionType.CHECK, ActionType.BET])
        else:
            actions.extend([ActionType.CALL, ActionType.RAISE, ActionType.ALL_IN])
            if to_call >= player.stack:
                # Must go all-in to call
                pass
            else:
                actions.append(ActionType.FOLD)
        
        # Can always fold
        if to_call > 0:
            actions.append(ActionType.FOLD)
        
        return actions
    
    def apply_action(self, seat_no: int, action: ActionType, amount: int = 0) -> bool:
        """Apply an action to the game state. Returns True if action was applied."""
        if self.state.action_seat_no != seat_no:
            return False
        
        legal = self.get_legal_actions(seat_no)
        if action not in legal:
            return False
        
        player = self.state.players[seat_no]
        to_call = self.state.current_bet - player.current_bet
        
        if action == ActionType.FOLD:
            player.is_folded = True
            player.is_active = False
        elif action == ActionType.CHECK:
            player.current_bet = self.state.current_bet
        elif action == ActionType.CALL:
            call_amount = min(to_call, player.stack)
            player.stack -= call_amount
            player.current_bet = self.state.current_bet
            self.state.pot_amount += call_amount
        elif action == ActionType.BET:
            bet_amount = min(amount, player.stack)
            player.stack -= bet_amount
            player.current_bet = bet_amount
            self.state.current_bet = bet_amount
            self.state.pot_amount += bet_amount
        elif action == ActionType.RAISE:
            raise_amount = min(to_call + amount, player.stack)
            total = self.state.current_bet + amount
            player.stack -= raise_amount
            player.current_bet = total
            self.state.current_bet = total
            self.state.pot_amount += raise_amount
        elif action == ActionType.ALL_IN:
            all_in_amount = player.stack
            player.stack = 0
            player.is_all_in = True
            player.current_bet += all_in_amount
            if player.current_bet > self.state.current_bet:
                self.state.current_bet = player.current_bet
            self.state.pot_amount += all_in_amount
        
        # Move to next player
        self._advance_action()
        return True
    
    def _advance_action(self):
        """Move to the next player"""
        # Find next active player
        seats = self.state.players_in_order
        current_idx = seats.index(self.state.action_seat_no) if self.state.action_seat_no in seats else -1
        
        # Look for next player who can act
        checked = 0
        while checked < len(seats):
            current_idx = (current_idx + 1) % len(seats)
            seat = seats[current_idx]
            if self.state.players[seat].can_act:
                # Check if betting round is complete
                if self._is_betting_round_complete():
                    self._end_betting_round()
                    return
                self.state.action_seat_no = seat
                return
            checked += 1
        
        # No more players
        self._end_betting_round()
    
    def _is_betting_round_complete(self) -> bool:
        """Check if current betting round is complete"""
        active = self.state.betting_players
        if not active:
            return True
        
        # All active players must have bet the same amount
        bets = [self.state.players[s].current_bet for s in active]
        return len(set(bets)) == 1
    
    def _end_betting_round(self):
        """End current betting round and advance phase"""
        # Move all bets to pot
        for player in self.state.players.values():
            player.total_bet += player.current_bet
            player.current_bet = 0
        
        # Check if only one player left
        active = self.state.active_players
        if len(active) <= 1:
            if len(active) == 1:
                # Award pot to last player
                self.state.players[active[0]].stack += self.state.pot_amount
            self.state.phase = GamePhase.SETTLED
            return
        
        # Advance phase
        if self.state.phase == GamePhase.PREFLOP:
            self.state.phase = GamePhase.FLOP
            # Burn 1, flop 3
            self.deck.burn()
            self.state.board_cards = self.deck.draw(3)
        elif self.state.phase == GamePhase.FLOP:
            self.state.phase = GamePhase.TURN
            self.deck.burn()
            self.state.board_cards.extend(self.deck.draw(1))
        elif self.state.phase == GamePhase.TURN:
            self.state.phase = GamePhase.RIVER
            self.deck.burn()
            self.state.board_cards.extend(self.deck.draw(1))
        elif self.state.phase == GamePhase.RIVER:
            self.state.phase = GamePhase.SHOWDOWN
            self._do_showdown()
        elif self.state.phase == GamePhase.SHOWDOWN:
            self.state.phase = GamePhase.SETTLED
        
        # Set first actor for new round
        self._set_first_actor()
    
    def _do_showdown(self):
        """Evaluate hands and determine winners"""
        active_players = [s for s in self.state.players if not self.state.players[s].is_folded]
        
        best_hand = None
        winners = []
        
        for seat in active_players:
            player = self.state.players[seat]
            hand_score = evaluate_hand(player.hole_cards, self.state.board_cards)
            player.showdown_cards = player.hole_cards
            player.hand_score = hand_score
            
            if best_hand is None or _compare(hand_score, best_hand) > 0:
                best_hand = hand_score
                winners = [seat]
            elif _compare(hand_score, best_hand) == 0:
                winners.append(seat)
        
        # Award pot to winners
        win_amount = self.state.pot_amount // len(winners)
        for seat in winners:
            self.state.players[seat].stack += win_amount
        
        # Mark non-winners as folded for display
        for seat in active_players:
            if seat not in winners:
                self.state.players[seat].is_folded = True
                self.state.players[seat].is_active = False
        
        self.state.phase = GamePhase.SETTLED

def _compare(a, b) -> int:
    """Compare hand scores"""
    if a[0] != b[0]:
        return -1 if a[0] < b[0] else 1
    for i in range(len(a[1])):
        if i >= len(b[1]):
            return 1
        if a[1][i] != b[1][i]:
            return -1 if a[1][i] < b[1][i] else 1
    return 0
```

---

## Phase G: AI System

### Task G1: AI Decision Engine

**Files:**
- Create: `backend/app/engine/ai_decision.py`
- Create: `backend/app/services/ai_service.py`

**Step 1: Create ai_decision.py**

```python
# app/engine/ai_decision.py
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
import random
from .card import Card
from .hand_rank import evaluate_hand, HAND_RANK_NAMES
from .state_machine import GameState, PlayerState, ActionType

class AIDecisionMode(Enum):
    CONSERVATIVE = "conservative"
    STANDARD = "standard"
    AGGRESSIVE = "aggressive"
    BLUFFER = "bluffer"

@dataclass
class AIDifficultyProfile:
    aggression: float = 0.5  # 0-1, higher = more likely to bet/raise
    bluff_rate: float = 0.15  # 0-1, probability of bluffing
    risk_tolerance: float = 0.5  # 0-1, higher = more likely to go all-in
    call_looseness: float = 0.5  # 0-1, higher = more likely to call
    raise_frequency: float = 0.3  # 0-1, frequency of raising vs calling
    all_in_threshold: float = 0.8  # hand strength threshold for all-in
    tilt_factor: float = 0.1  # how much losses affect play
    adaptability: float = 0.5  # how quickly AI adapts to table

class AIDecisionEngine:
    """AI decision engine for Texas Hold'em"""
    
    def __init__(self, profile: AIDifficultyProfile):
        self.profile = profile
        self.recent_hands: List[Tuple[int, bool]] = []  # (hand_strength, won)
        self.current_tilt = 0.0
    
    def evaluate_hand_strength(self, hole_cards: List[Card], board_cards: List[Card], 
                                 num_players: int) -> float:
        """Evaluate hand strength as a float between 0 and 1"""
        if len(hole_cards) < 2:
            return 0.0
        
        # Get base hand evaluation
        hand_score = evaluate_hand(hole_cards, board_cards)
        hand_rank = hand_score[0]  # 0-9 scale
        
        # Convert to 0-1 scale (royal flush = best)
        base_strength = 1.0 - (hand_rank / 9.0)
        
        # Adjust for kickers and tiebreakers
        if len(hand_score) > 1:
            kicker_bonus = sum(hand_score[1]) / (15 * len(hand_score[1]))
            base_strength += kicker_bonus * 0.1
        
        # Adjust for number of opponents (more opponents = lower value of marginal hands)
        if num_players > 2:
            reduction = min(0.2, (num_players - 2) * 0.05)
            base_strength -= reduction
        
        # Adjust for position in hand (are cards yet to come?)
        cards_remaining = 5 - len(board_cards)
        if cards_remaining > 0:
            # Potential to improve
            if base_strength < 0.5:
                # Drawing hands worth more with cards remaining
                base_strength += cards_remaining * 0.05
        
        return max(0.0, min(1.0, base_strength))
    
    def get_action(self, game_state: GameState, seat_no: int,
                   personality_mods: Optional[Dict[str, float]] = None) -> Tuple[ActionType, int]:
        """
        Determine AI action. Returns (action_type, amount).
        """
        player = game_state.players[seat_no]
        if not player.can_act:
            return ActionType.FOLD, 0
        
        # Apply personality modifiers
        profile = self._apply_personality_mods(personality_mods)
        
        # Calculate hand strength
        hand_strength = self.evaluate_hand_strength(
            player.hole_cards,
            game_state.board_cards,
            len(game_state.active_players)
        )
        
        # Adjust for tilt
        effective_strength = hand_strength - self.current_tilt
        
        # Get legal actions
        legal_actions = game_state.get_legal_actions(seat_no)
        if not legal_actions:
            return ActionType.FOLD, 0
        
        # Calculate pot odds
        to_call = game_state.current_bet - player.current_bet
        pot_odds = to_call / (game_state.pot_amount + to_call) if to_call > 0 else 0
        
        # Apply tilt based on recent performance
        self._update_tilt(hand_strength, game_state.phase)
        
        # Decision logic
        if ActionType.ALL_IN in legal_actions:
            if effective_strength >= profile.all_in_threshold:
                return ActionType.ALL_IN, player.stack
        
        if ActionType.RAISE in legal_actions:
            if effective_strength >= profile.aggression:
                raise_amount = self._calculate_raise_amount(
                    game_state, player, effective_strength, profile
                )
                if raise_amount > 0:
                    return ActionType.RAISE, raise_amount
        
        if ActionType.BET in legal_actions:
            if effective_strength >= profile.aggression * 0.8:
                bet_amount = self._calculate_bet_amount(
                    game_state, player, effective_strength
                )
                if bet_amount > 0:
                    return ActionType.BET, bet_amount
        
        if ActionType.CALL in legal_actions:
            # Call if hand is strong enough or pot odds are good
            if effective_strength >= profile.call_looseness or pot_odds < 0.3:
                if to_call <= player.stack:
                    return ActionType.CALL, to_call
        
        if ActionType.CHECK in legal_actions:
            return ActionType.CHECK, 0
        
        return ActionType.FOLD, 0
    
    def _apply_personality_mods(self, mods: Optional[Dict[str, float]]) -> AIDifficultyProfile:
        """Apply personality modifications to base profile"""
        if not mods:
            return self.profile
        
        result = AIDifficultyProfile(
            aggression=self.profile.aggression * mods.get("aggression", 1.0),
            bluff_rate=self.profile.bluff_rate * mods.get("bluff_rate", 1.0),
            risk_tolerance=self.profile.risk_tolerance * mods.get("risk_tolerance", 1.0),
            call_looseness=self.profile.call_looseness * mods.get("call_looseness", 1.0),
            raise_frequency=self.profile.raise_frequency * mods.get("raise_frequency", 1.0),
            all_in_threshold=max(0.5, self.profile.all_in_threshold - mods.get("aggression", 0) * 0.1),
            tilt_factor=self.profile.tilt_factor,
            adaptability=self.profile.adaptability
        )
        return result
    
    def _calculate_raise_amount(self, game_state: GameState, player: PlayerState,
                                 strength: float, profile: AIDifficultyProfile) -> int:
        """Calculate raise amount based on hand strength and profile"""
        base_multiplier = 2 + strength * 2  # 2-4x based on strength
        variance = random.uniform(0.8, 1.2)
        
        # Small raises when tight, bigger when aggressive
        if profile.aggression < 0.4:
            return game_state.big_blind * 3
        elif profile.aggression < 0.6:
            return int(game_state.pot_amount * 0.5 * base_multiplier * variance)
        else:
            return int(game_state.pot_amount * base_multiplier * variance)
    
    def _calculate_bet_amount(self, game_state: GameState, player: PlayerState,
                              strength: float) -> int:
        """Calculate bet amount for a value bet"""
        base = game_state.pot_amount * 0.6
        variance = random.uniform(0.7, 1.3)
        return int(base * strength * variance)
    
    def _update_tilt(self, hand_strength: float, phase: str):
        """Update tilt based on hand outcome"""
        if phase == "settled" or phase == "showdown":
            if hand_strength < 0.3:
                self.current_tilt = min(0.3, self.current_tilt + self.profile.tilt_factor)
            else:
                self.current_tilt = max(0.0, self.current_tilt - self.profile.tilt_factor * 0.5)
    
    def should_bluff(self, game_state: GameState, player: PlayerState) -> bool:
        """Determine if AI should attempt a bluff"""
        if not game_state.board_cards:
            return False
        
        # Bluffs more likely when:
        # - Board looks scary (pairs, flush draws, straight draws)
        # - Player has been playing conservatively
        # - Random factor based on bluff_rate
        
        board_scare = self._board_scare_factor(game_state.board_cards)
        base_prob = self.profile.bluff_rate * board_scare
        
        return random.random() < base_prob
    
    def _board_scare_factor(self, board: List[Card]) -> float:
        """Calculate how 'scary' the board looks for bluffs"""
        # Simplified - check for pairs, flush potential, straight potential
        scare = 0.5
        
        # Check for pair on board
        ranks = [c.rank for c in board]
        if len(ranks) != len(set(ranks)):
            scare += 0.2
        
        # Check for flush possibility (3 of same suit)
        suits = [c.suit for c in board]
        suit_counts = {s: suits.count(s) for s in set(suits)}
        if 3 in suit_counts.values():
            scare += 0.2
        
        return min(1.0, scare)
```

---

## Verification

After each phase, run these verification steps:

**Backend Verification:**
1. Run: `cd backend && python -c "from app.main import app; print('FastAPI app loads OK')"`
2. Run: `cd backend && python -c "from app.models import *; print('All models import OK')"`
3. Run: `cd backend && python -c "from app.engine import *; print('Engine imports OK')"`

**Frontend Verification:**
1. Run: `cd frontend && npm run type-check`
   Expected: No TypeScript errors
2. Run: `cd frontend && npm run build`
   Expected: Build succeeds

**Integration Test:**
1. Start backend: `cd backend && uvicorn app.main:app --reload`
2. Start frontend: `cd frontend && npm run dev`
3. Open browser to http://localhost:3000
4. Verify login page loads

---

## Rollback Plan

If any phase fails:
1. Revert to last working commit
2. Document what failed
3. Fix and retry only the failed phase

## Notes

- All poker logic lives in `backend/app/engine/`
- Engine has no HTTP/WebSocket dependencies - pure business logic
- Frontend uses Pinia stores for all game state
- WebSocket used ONLY for real-time updates, not game logic
- Backend is authoritative for all game state

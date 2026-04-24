<template>
  <div class="auth-layout">
    <div class="auth-backdrop"></div>
    <div class="auth-layout__inner">
      <section class="auth-story">
        <p class="section-eyebrow">Genshin Poker</p>
        <h1>入座，发牌，开局。</h1>
        <p>和角色同桌打德扑，快速建房或加入牌局。</p>

        <div class="auth-cast" aria-hidden="true">
          <img class="auth-cast__image auth-cast__image--front" src="/assets/featured/character-1.png" alt="" />
          <img class="auth-cast__image auth-cast__image--back" src="/assets/featured/character-3.png" alt="" />
        </div>

        <div class="auth-story__notes">
          <article class="surface-panel grain-overlay">
            <strong>开房</strong>
            <span>创建房间，邀请玩家或添加 AI。</span>
          </article>
          <article class="surface-panel grain-overlay">
            <strong>牌桌</strong>
            <span>看牌、下注、摊牌。</span>
          </article>
        </div>
      </section>

      <main class="auth-slot">
        <slot />
      </main>
    </div>
  </div>
</template>

<style lang="scss" scoped>
.auth-layout {
  position: relative;
  min-height: 100vh;
  overflow: hidden;
}

.auth-backdrop {
  position: fixed;
  inset: 0;
  background:
    linear-gradient(110deg, color-mix(in oklab, var(--bg-canvas-strong) 86%, black) 0 38%, transparent 38% 100%),
    radial-gradient(circle at 26% 28%, color-mix(in oklab, var(--brand-gold) 18%, transparent), transparent 24%),
    radial-gradient(circle at 74% 12%, color-mix(in oklab, var(--brand-wine) 28%, transparent), transparent 30%),
    linear-gradient(135deg, color-mix(in oklab, var(--bg-canvas-strong) 88%, black) 0%, color-mix(in oklab, var(--bg-panel) 84%, black) 44%, color-mix(in oklab, var(--brand-wine-strong) 72%, black) 100%);
}

.auth-layout__inner {
  position: relative;
  z-index: 1;
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(380px, 460px);
  align-items: center;
  min-height: 100vh;
  width: min(calc(100% - 3rem), 1280px);
  margin: 0 auto;
  gap: var(--space-7);
  padding: var(--space-7) 0;
}

.auth-story {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}

.auth-story h1 {
  max-width: 10ch;
  font-family: var(--font-display);
  font-size: clamp(3rem, 5vw, 4.8rem);
  line-height: 0.98;
}

.auth-story p {
  max-width: 58ch;
  color: var(--text-secondary);
  font-size: var(--text-lg);
}

.auth-cast {
  position: relative;
  min-height: clamp(18rem, 42vh, 31rem);
  margin: calc(var(--space-4) * -1) 0 0;
  pointer-events: none;
}

.auth-cast::before {
  content: "";
  position: absolute;
  left: clamp(1rem, 7vw, 7rem);
  right: clamp(0rem, 6vw, 5rem);
  bottom: 8%;
  height: 42%;
  border: 1px solid color-mix(in oklab, var(--brand-gold) 24%, transparent);
  background:
    linear-gradient(90deg, color-mix(in oklab, var(--brand-gold) 14%, transparent), transparent 58%),
    color-mix(in oklab, var(--bg-canvas) 52%, black);
  transform: skewX(-9deg);
}

.auth-cast__image {
  position: absolute;
  bottom: 0;
  width: min(42vw, 19rem);
  max-height: clamp(18rem, 44vh, 31rem);
  object-fit: cover;
  object-position: center 18%;
  filter: drop-shadow(0 30px 36px oklch(0 0 0 / 0.36));
}

.auth-cast__image--front {
  left: clamp(0rem, 4vw, 3rem);
  z-index: 2;
  transform: rotate(-4deg);
}

.auth-cast__image--back {
  left: clamp(12rem, 22vw, 22rem);
  bottom: 6%;
  z-index: 1;
  width: min(34vw, 15rem);
  opacity: 0.72;
  transform: rotate(7deg);
}

.auth-story__notes {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
  margin-top: var(--space-2);
}

.auth-story__notes article {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-5);
}

.auth-story__notes strong {
  color: var(--brand-cream);
  font-size: var(--text-lg);
}

.auth-story__notes span {
  color: var(--text-secondary);
  font-size: var(--text-sm);
}

.auth-slot {
  position: relative;
}

@media (max-width: 980px) {
  .auth-layout__inner {
    grid-template-columns: 1fr;
    width: min(calc(100% - 2rem), 720px);
    gap: var(--space-6);
  }

  .auth-story h1 {
    max-width: 12ch;
    font-size: clamp(2.5rem, 8vw, 4rem);
  }

  .auth-cast {
    min-height: 20rem;
  }

  .auth-cast__image {
    width: min(58vw, 18rem);
  }

  .auth-cast__image--back {
    left: min(42vw, 16rem);
    width: min(46vw, 14rem);
  }
}

@media (max-width: 640px) {
  .auth-layout__inner {
    width: min(calc(100% - 1.25rem), 100%);
    padding: var(--space-5) 0;
  }

  .auth-story__notes {
    grid-template-columns: 1fr;
  }

  .auth-cast {
    min-height: 18rem;
    margin-top: 0;
  }

  .auth-cast__image--front {
    left: -0.5rem;
  }

  .auth-cast__image--back {
    left: 42%;
  }

  .auth-story p {
    font-size: var(--text-md);
  }
}
</style>

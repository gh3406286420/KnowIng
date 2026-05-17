<template>
  <div class="app-layout">
    <aside class="sidebar" :class="{ collapsed: store.sidebarCollapsed }">
      <div class="sidebar-header">
        <span v-if="!store.sidebarCollapsed" class="logo">wwKnowing</span>
        <button class="icon-btn" @click="store.sidebarCollapsed = !store.sidebarCollapsed">
          {{ store.sidebarCollapsed ? '☰' : '✕' }}
        </button>
      </div>
      <nav class="sidebar-nav">
        <router-link to="/" class="nav-item" :title="'题库'">
          <span class="nav-icon">📂</span>
          <span v-if="!store.sidebarCollapsed" class="nav-label">题库</span>
        </router-link>
        <router-link to="/collection" class="nav-item" :title="'收藏'">
          <span class="nav-icon">⭐</span>
          <span v-if="!store.sidebarCollapsed" class="nav-label">收藏</span>
        </router-link>
        <router-link to="/extract" class="nav-item" :title="'AI提取'">
          <span class="nav-icon">🤖</span>
          <span v-if="!store.sidebarCollapsed" class="nav-label">AI提取</span>
        </router-link>
        <router-link to="/query" class="nav-item" :title="'AI问答'">
          <span class="nav-icon">💬</span>
          <span v-if="!store.sidebarCollapsed" class="nav-label">AI问答</span>
        </router-link>
        <router-link to="/settings" class="nav-item" :title="'设置'">
          <span class="nav-icon">⚙️</span>
          <span v-if="!store.sidebarCollapsed" class="nav-label">设置</span>
        </router-link>
      </nav>
      <div v-if="!store.sidebarCollapsed" class="sidebar-stats">
        <div class="stat-item">
          <span class="stat-value">{{ store.stats.todayCount }}</span>
          <span class="stat-label">今日</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ store.stats.totalPracticed }}</span>
          <span class="stat-label">总计</span>
        </div>
        <div class="stat-item">
          <span class="stat-value">{{ store.stats.masteredCount }}</span>
          <span class="stat-label">掌握</span>
        </div>
      </div>
      <div class="sidebar-footer">
        <button class="icon-btn" @click="toggleTheme" :title="store.theme === 'dark' ? '切换到亮色模式' : '切换到暗色模式'">
          {{ store.theme === 'dark' ? '🌙' : '☀️' }}
        </button>
      </div>
    </aside>
    <main class="main-content">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { onMounted } from 'vue'
import { api } from './api/index.js'
import { store } from './stores/app.js'

async function loadStats() {
  try {
    store.stats = await api.getStatsSummary()
  } catch (e) {
    console.error('Failed to load stats:', e)
  }
}

function initTheme() {
  const saved = localStorage.getItem('theme')
  if (saved === 'light' || saved === 'dark') {
    store.theme = saved
  } else if (window.matchMedia('(prefers-color-scheme: light)').matches) {
    store.theme = 'light'
  }
  document.documentElement.setAttribute('data-theme', store.theme)
}

function toggleTheme() {
  store.theme = store.theme === 'dark' ? 'light' : 'dark'
  localStorage.setItem('theme', store.theme)
  document.documentElement.setAttribute('data-theme', store.theme)
}

onMounted(() => {
  initTheme()
  loadStats()
})
</script>

<style scoped>
.app-layout {
  display: flex;
  min-height: 100vh;
}

.sidebar {
  width: 220px;
  background: var(--bg-card);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  transition: width 0.3s;
  flex-shrink: 0;
}
.sidebar.collapsed {
  width: 60px;
}
.sidebar-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px;
  border-bottom: 1px solid var(--border);
}
.logo {
  font-size: 18px;
  font-weight: 700;
  color: var(--primary-light);
}
.sidebar-nav {
  flex: 1;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: var(--radius);
  color: var(--text-secondary);
  text-decoration: none;
  transition: all 0.2s;
}
.nav-item:hover {
  background: var(--bg-hover);
  color: var(--text);
  text-decoration: none;
}
.nav-item.router-link-active {
  background: var(--primary);
  color: white;
}
.nav-icon {
  font-size: 20px;
  width: 24px;
  text-align: center;
  flex-shrink: 0;
}
.nav-label {
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
}

.sidebar-stats {
  padding: 12px 16px;
  border-top: 1px solid var(--border);
  display: flex;
  gap: 12px;
}
.sidebar-footer {
  padding: 8px 16px;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: center;
}
.stat-item {
  flex: 1;
  text-align: center;
}
.stat-value {
  display: block;
  font-size: 20px;
  font-weight: 700;
  color: var(--primary-light);
}
.stat-label {
  font-size: 11px;
  color: var(--text-muted);
}

.main-content {
  flex: 1;
  overflow-y: auto;
}
</style>
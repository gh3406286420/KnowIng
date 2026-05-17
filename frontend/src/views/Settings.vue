<template>
  <div class="page">
    <div class="page-header">
      <h1 class="page-title">⚙️ 设置</h1>
    </div>

    <div class="card" style="margin-bottom:20px;">
      <h3 style="margin-bottom:16px;">AI 配置</h3>
      <div class="form-group">
        <label>API Key</label>
        <div style="display:flex;gap:8px;">
          <input
            v-model="form.apiKey"
            class="input"
            :type="showKey ? 'text' : 'password'"
            placeholder="输入你的 API Key"
          />
          <button class="btn btn-sm btn-outline" @click="showKey = !showKey">
            {{ showKey ? '🙈' : '👁️' }}
          </button>
        </div>
      </div>
      <div class="form-group">
        <label>模型名称</label>
        <input v-model="form.modelName" class="input" placeholder="例如: gpt-3.5-turbo, deepseek-chat" />
      </div>
      <div class="form-group">
        <label>API 地址</label>
        <input v-model="form.apiUrl" class="input" placeholder="例如: https://api.openai.com/v1" />
      </div>
      <div class="form-group">
        <label class="checkbox-label">
          <input type="checkbox" v-model="form.webSearchEnabled" />
          <span>AI问答时默认开启联网搜索</span>
        </label>
      </div>
    </div>

    <!-- Stats -->
    <div class="card" style="margin-bottom:20px;">
      <h3 style="margin-bottom:16px;">学习统计</h3>
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-value">{{ stats.totalQuestions }}</div>
          <div class="stat-label">总题目数</div>
        </div>
        <div class="stat-card">
          <div class="stat-value">{{ stats.totalPracticed }}</div>
          <div class="stat-label">总练习次数</div>
        </div>
        <div class="stat-card">
          <div class="stat-value" style="color:var(--success)">{{ stats.todayCount }}</div>
          <div class="stat-label">今日刷题</div>
        </div>
        <div class="stat-card">
          <div class="stat-value" style="color:var(--primary-light)">{{ stats.masteredCount }}</div>
          <div class="stat-label">已掌握</div>
        </div>
        <div class="stat-card">
          <div class="stat-value" style="color:var(--warning)">{{ stats.collectionCount }}</div>
          <div class="stat-label">收藏中</div>
        </div>
      </div>
    </div>

    <!-- Daily heatmap -->
    <div class="card">
      <h3 style="margin-bottom:12px;">刷题日历</h3>
      <div class="heatmap-controls" style="margin-bottom:12px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
        <button class="btn btn-sm" :class="heatmapMode === 'days' && heatmapDays === 90 ? 'btn-primary' : 'btn-outline'" @click="setHeatmapMode('days', 90)">近3月</button>
        <button class="btn btn-sm" :class="heatmapMode === 'days' && heatmapDays === 180 ? 'btn-primary' : 'btn-outline'" @click="setHeatmapMode('days', 180)">近6月</button>
        <button class="btn btn-sm" :class="heatmapMode === 'days' && heatmapDays === 365 ? 'btn-primary' : 'btn-outline'" @click="setHeatmapMode('days', 365)">近1年</button>
        <span style="color:var(--border);margin:0 4px;">|</span>
        <select v-model="selectedYear" class="select" style="width:auto;padding:4px 8px;font-size:13px;" @change="setHeatmapMode('year')">
          <option v-for="y in availableYears" :key="y" :value="y">{{ y }} 年</option>
        </select>
        <button v-if="heatmapMode === 'year'" class="btn btn-sm btn-primary" disabled>{{ selectedYear }} 年</button>
      </div>
      <div class="heatmap">
        <div v-for="week in heatmapWeeks" :key="week[0]" class="heatmap-week">
          <div
            v-for="day in week"
            :key="day.date"
            class="heatmap-day"
            :class="dayLevel(day.count)"
            :title="`${day.date}: ${day.count} 题`"
          />
        </div>
      </div>
    </div>

    <!-- Save button -->
    <div style="margin-top:20px;text-align:right;">
      <button class="btn btn-primary btn-lg" @click="saveSettings">💾 保存设置</button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api/index.js'
import { store } from '../stores/app.js'

const form = ref({
  apiKey: '',
  modelName: 'gpt-3.5-turbo',
  apiUrl: 'https://api.openai.com/v1',
  webSearchEnabled: false,
})
const showKey = ref(false)
const stats = ref({ totalQuestions: 0, totalPracticed: 0, todayCount: 0, masteredCount: 0, collectionCount: 0 })
const heatmapRaw = ref({})
const heatmapDays = ref(365)
const heatmapMode = ref('days') // 'days' | 'year'
const selectedYear = ref(new Date().getFullYear())

const availableYears = computed(() => {
  const current = new Date().getFullYear()
  const years = []
  for (let y = current; y >= current - 5; y--) years.push(y)
  return years
})

function setHeatmapMode(mode, days) {
  if (mode === 'days') {
    heatmapMode.value = 'days'
    heatmapDays.value = days
  } else {
    heatmapMode.value = 'year'
  }
  loadHeatmap()
}

const heatmapWeeks = computed(() => {
  const data = heatmapRaw.value
  const result = []
  let currentWeek = []
  const today = new Date()
  let startDate, endDate

  if (heatmapMode.value === 'year') {
    const year = selectedYear.value
    startDate = new Date(year, 0, 1)
    endDate = year === today.getFullYear() ? today : new Date(year, 11, 31)
  } else {
    startDate = new Date(today)
    startDate.setDate(startDate.getDate() - heatmapDays.value + 1)
    endDate = today
  }
  // Align to Sunday
  const d = new Date(startDate)
  d.setDate(d.getDate() - d.getDay())

  for (; d <= endDate; d.setDate(d.getDate() + 1)) {
    const dateStr = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
    currentWeek.push({ date: dateStr, count: data[dateStr] || 0 })
    if (d.getDay() === 6) {
      result.push(currentWeek)
      currentWeek = []
    }
  }
  if (currentWeek.length) result.push(currentWeek)
  return result
})

function dayLevel(count) {
  if (count === 0) return 'level-0'
  if (count <= 3) return 'level-1'
  if (count <= 7) return 'level-2'
  if (count <= 15) return 'level-3'
  return 'level-4'
}

async function loadSettings() {
  try {
    const s = await api.getSettings()
    form.value = {
      apiKey: s.api_key,
      modelName: s.model_name,
      apiUrl: s.api_url,
      webSearchEnabled: s.web_search_enabled,
    }
  } catch (e) {
    console.error('Failed to load settings:', e)
  }
}

async function loadStats() {
  try {
    stats.value = await api.getStatsSummary()
    store.stats = stats.value
  } catch (e) {
    console.error('Failed to load stats:', e)
  }
}

async function loadHeatmap() {
  try {
    if (heatmapMode.value === 'year') {
      heatmapRaw.value = await api.getHeatmap(365, selectedYear.value)
    } else {
      heatmapRaw.value = await api.getHeatmap(heatmapDays.value)
    }
  } catch (e) {
    console.error('Failed to load heatmap:', e)
  }
}

async function saveSettings() {
  try {
    await api.updateSettings({
      api_key: form.value.apiKey,
      model_name: form.value.modelName,
      api_url: form.value.apiUrl,
      web_search_enabled: form.value.webSearchEnabled,
    })
    alert('设置已保存')
  } catch (e) {
    alert('保存失败：' + e.message)
  }
}

onMounted(() => {
  loadSettings()
  loadStats()
  loadHeatmap()
})
</script>

<style scoped>
.form-group {
  margin-bottom: 16px;
}
.form-group label {
  display: block;
  font-size: 14px;
  color: var(--text-secondary);
  margin-bottom: 6px;
  font-weight: 500;
}
.checkbox-label {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  font-size: 14px;
}
.checkbox-label input {
  width: 18px;
  height: 18px;
  accent-color: var(--primary);
}
.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 12px;
}
.stat-card {
  padding: 16px;
  background: var(--bg);
  border-radius: var(--radius);
  text-align: center;
}
.stat-value {
  font-size: 28px;
  font-weight: 700;
  margin-bottom: 4px;
}
.stat-label {
  font-size: 13px;
  color: var(--text-muted);
}

/* Heatmap */
.heatmap {
  display: flex;
  gap: 3px;
  overflow-x: auto;
  padding: 8px 0;
}
.heatmap-week {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.heatmap-day {
  width: 12px;
  height: 12px;
  border-radius: 2px;
  background: var(--bg);
  transition: background 0.2s;
}
.heatmap-day.level-0 { background: var(--heatmap-0); }
.heatmap-day.level-1 { background: var(--heatmap-1); }
.heatmap-day.level-2 { background: var(--heatmap-2); }
.heatmap-day.level-3 { background: var(--heatmap-3); }
.heatmap-day.level-4 { background: var(--heatmap-4); }
.heatmap-day:hover {
  outline: 2px solid var(--text);
  outline-offset: 1px;
}
</style>
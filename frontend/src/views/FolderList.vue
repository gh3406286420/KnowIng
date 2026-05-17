<template>
  <div class="page">
    <div class="page-header">
      <h1 class="page-title">题库</h1>
      <div class="header-actions">
        <button class="btn btn-primary" @click="showCreateModal = true">+ 新建文件夹</button>
      </div>
    </div>

    <!-- Heatmap -->
    <div class="card" style="margin-bottom: 24px;">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
        <div style="display:flex;align-items:center;gap:12px;">
          <h3>刷题热力图</h3>
          <select v-model="selectedYear" class="select" style="width:auto;padding:4px 8px;font-size:13px;" @change="loadHeatmap">
            <option v-for="y in availableYears" :key="y" :value="y">{{ y }} 年</option>
          </select>
        </div>
        <span style="font-size:13px;color:var(--text-muted);">{{ statsText }}</span>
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

    <!-- Folder list -->
    <div class="folder-list">
      <div
        v-for="folder in folders"
        :key="folder.id"
        class="folder-card"
        @click="$router.push(`/folder/${folder.id}`)"
      >
        <div class="folder-icon">📁</div>
        <div class="folder-info">
          <div class="folder-name">{{ folder.name }}</div>
          <div class="folder-meta">
            {{ folder.question_count }} 题
            <span v-if="folder.folder_type === 'main_bank'" class="badge badge-primary">大题</span>
            <span v-if="folder.folder_type === 'collection'" class="badge badge-warning">收藏</span>
          </div>
        </div>
        <button class="icon-btn" @click.stop="confirmDelete(folder)" title="删除">🗑️</button>
      </div>
      <div v-if="folders.length === 0" class="empty-state">
        <div class="icon">📂</div>
        <p>暂无文件夹，点击上方按钮创建</p>
      </div>
    </div>

    <!-- Create folder modal -->
    <div v-if="showCreateModal" class="modal-overlay" @click.self="showCreateModal = false">
      <div class="modal">
        <h3>新建文件夹</h3>
        <input v-model="newFolderName" class="input" placeholder="文件夹名称" @keyup.enter="createFolder" />
        <div class="modal-actions">
          <button class="btn btn-outline" @click="showCreateModal = false">取消</button>
          <button class="btn btn-primary" @click="createFolder">创建</button>
        </div>
      </div>
    </div>

    <!-- Delete confirm modal -->
    <div v-if="deleteTarget" class="modal-overlay" @click.self="deleteTarget = null">
      <div class="modal">
        <h3>确认删除</h3>
        <p>确定要删除「{{ deleteTarget.name }}」吗？其下所有内容将被删除。</p>
        <div class="modal-actions">
          <button class="btn btn-outline" @click="deleteTarget = null">取消</button>
          <button class="btn btn-error" @click="doDelete">删除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api/index.js'
import { store } from '../stores/app.js'

const folders = ref([])
const showCreateModal = ref(false)
const newFolderName = ref('')
const deleteTarget = ref(null)
const heatmapRaw = ref({})
const selectedYear = ref(new Date().getFullYear())

const availableYears = computed(() => {
  const current = new Date().getFullYear()
  const years = []
  for (let y = current; y >= current - 5; y--) years.push(y)
  return years
})

const statsText = computed(() => {
  const s = store.stats
  return `今日 ${s.todayCount} 题 · 总计 ${s.totalPracticed} 题 · 掌握 ${s.masteredCount} 题`
})

const heatmapWeeks = computed(() => {
  const data = heatmapRaw.value
  const result = []
  let currentWeek = []
  const year = selectedYear.value
  const today = new Date()
  const startDate = new Date(year, 0, 1) // Jan 1
  const endDate = year === today.getFullYear() ? today : new Date(year, 11, 31) // Dec 31 or today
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

async function loadFolders() {
  folders.value = await api.getFolders()
}

async function loadHeatmap() {
  heatmapRaw.value = await api.getHeatmap(365, selectedYear.value)
}

async function loadStats() {
  store.stats = await api.getStatsSummary()
}

async function createFolder() {
  if (!newFolderName.value.trim()) return
  await api.createFolder({ name: newFolderName.value.trim() })
  newFolderName.value = ''
  showCreateModal.value = false
  await loadFolders()
}

function confirmDelete(folder) {
  deleteTarget.value = folder
}

async function doDelete() {
  if (!deleteTarget.value) return
  await api.deleteFolder(deleteTarget.value.id)
  deleteTarget.value = null
  await loadFolders()
}

onMounted(() => {
  loadFolders()
  loadHeatmap()
  loadStats()
})
</script>

<style scoped>
.folder-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}
.folder-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius-lg);
  cursor: pointer;
  transition: all 0.2s;
}
.folder-card:hover {
  border-color: var(--primary);
  transform: translateY(-2px);
}
.folder-icon {
  font-size: 32px;
  flex-shrink: 0;
}
.folder-info {
  flex: 1;
  min-width: 0;
}
.folder-name {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.folder-meta {
  font-size: 13px;
  color: var(--text-muted);
  display: flex;
  align-items: center;
  gap: 8px;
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

.header-actions {
  display: flex;
  gap: 8px;
}
</style>
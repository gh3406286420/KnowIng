<template>
  <div class="page">
    <div class="page-header">
      <div class="breadcrumb">
        <a @click="$router.push('/')" style="cursor:pointer;color:var(--text-secondary)">题库</a>
        <span style="color:var(--text-muted);margin:0 8px">/</span>
        <span>{{ folder?.name || '加载中...' }}</span>
      </div>
      <div class="header-actions">
        <button class="btn btn-outline btn-sm" @click="shuffleQuestions" :disabled="!questions.length">🔀 打乱</button>
        <button class="btn btn-outline btn-sm" @click="resetAllStatus" :disabled="!questions.length">🔄 重置完成状态</button>
        <button class="btn btn-warning" @click="startTest">⏱ 模拟测试</button>
        <button class="btn btn-primary" @click="showAddModal = true">+ 添加题目</button>
      </div>
    </div>

    <!-- Stats bar -->
    <div class="stats-bar">
      <span class="badge badge-muted">共 {{ questions.length }} 题</span>
      <span class="badge badge-success">掌握 {{ masteredCount }}</span>
      <span class="badge badge-warning">收藏 {{ collectedCount }}</span>
    </div>

    <!-- Question grid -->
    <div class="card">
      <div class="grid-2d" @click="contextMenu.qid = null">
        <div
          v-for="(q, idx) in questions"
          :key="q.id"
          class="grid-item"
          :class="{
            done: q.mastered,
            collected: q.collection_level > 0 && !q.mastered,
            active: currentQid === q.id,
          }"
          @click="$router.push(`/folder/${folderId}/question/${q.id}`)"
          @contextmenu.prevent.stop="showContextMenu($event, q)"
          :title="`第${idx + 1}题（右键设置状态）`"
        >
          {{ idx + 1 }}
        </div>
      </div>
      <!-- Context menu -->
      <div
        v-if="contextMenu.qid"
        class="context-menu"
        :style="{ left: contextMenu.x + 'px', top: contextMenu.y + 'px' }"
      >
        <div class="context-item" @click.stop="toggleQuestionStatus">
          {{ contextMenu.mastered ? '🔄 标记为未完成' : '✅ 标记为已完成' }}
        </div>
      </div>
      <div v-if="questions.length === 0" class="empty-state">
        <div class="icon">📝</div>
        <p>暂无题目</p>
      </div>
    </div>

    <!-- Add question modal -->
    <div v-if="showAddModal" class="modal-overlay" @click.self="showAddModal = false">
      <div class="modal" style="max-width:700px">
        <h3>添加题目</h3>
        <div class="form-group">
          <label>题目类型</label>
          <select v-model="newQuestion.type" class="select">
            <option value="text">文本题</option>
            <option value="choice">选择题</option>
          </select>
        </div>
        <div class="form-group">
          <label>题目内容</label>
          <textarea v-model="newQuestion.text" class="input" rows="3" placeholder="请输入题目内容"></textarea>
        </div>
        <div v-if="newQuestion.type === 'choice'" class="form-group">
          <label>选项（每行一个选项）</label>
          <textarea v-model="newQuestion.optionsText" class="input" rows="4" placeholder="A. 选项一&#10;B. 选项二&#10;C. 选项三"></textarea>
        </div>
        <div class="form-group">
          <label>答案</label>
          <textarea v-model="newQuestion.answer" class="input" rows="2" placeholder="参考答案（可选）"></textarea>
        </div>
        <div class="form-group">
          <label>解析</label>
          <textarea v-model="newQuestion.explanation" class="input" rows="2" placeholder="答案解析（可选）"></textarea>
        </div>
        <div class="modal-actions">
          <button class="btn btn-outline" @click="showAddModal = false">取消</button>
          <button class="btn btn-primary" @click="addQuestion">添加</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api/index.js'

const route = useRoute()
const router = useRouter()
const folderId = computed(() => parseInt(route.params.id))

const folder = ref(null)
const questions = ref([])
const showAddModal = ref(false)
const currentQid = ref(null)
const contextMenu = ref({ qid: null, x: 0, y: 0, mastered: false })

const newQuestion = ref({
  type: 'text',
  text: '',
  optionsText: '',
  answer: '',
  explanation: '',
})

const masteredCount = computed(() => questions.value.filter(q => q.mastered).length)
const collectedCount = computed(() => questions.value.filter(q => q.collection_level > 0).length)

async function load() {
  const id = folderId.value
  try {
    folder.value = await api.getFolder(id)
  } catch (e) {
    folder.value = { name: '未知文件夹' }
  }
  questions.value = await api.getQuestions(id)
}

async function shuffleQuestions() {
  await api.shuffleQuestions(folderId.value)
  await load()
}

function startTest() {
  router.push(`/test/${folderId.value}`)
}

function showContextMenu(event, q) {
  contextMenu.value = { qid: q.id, x: event.clientX, y: event.clientY, mastered: q.mastered }
}

async function toggleQuestionStatus() {
  const qid = contextMenu.value.qid
  contextMenu.value.qid = null
  await api.resetQuestionStatus(qid)
  await load()
}

async function resetAllStatus() {
  if (!confirm('确定要重置当前文件夹所有题目的完成状态吗？')) return
  await api.resetFolderStatus(folderId.value)
  await load()
}

async function addQuestion() {
  if (!newQuestion.value.text.trim()) return
  let options = null
  if (newQuestion.value.type === 'choice' && newQuestion.value.optionsText.trim()) {
    const lines = newQuestion.value.optionsText.trim().split('\n').filter(l => l.trim())
    options = JSON.stringify(lines.map(l => {
      const parts = l.split(/[.、．\s]/)
      if (parts.length > 1) return { label: parts[0], text: parts.slice(1).join(' ').trim() }
      return { label: '', text: l.trim() }
    }))
  }
  await api.createQuestion({
    folder_id: folderId.value,
    question_type: newQuestion.value.type,
    question_text: newQuestion.value.text.trim(),
    options,
    answer: newQuestion.value.answer.trim() || null,
    explanation: newQuestion.value.explanation.trim() || null,
  })
  newQuestion.value = { type: 'text', text: '', optionsText: '', answer: '', explanation: '' }
  showAddModal.value = false
  await load()
}

onMounted(load)
</script>

<style scoped>
.breadcrumb {
  font-size: 16px;
  color: var(--text);
}
.header-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.stats-bar {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
}
.form-group {
  margin-bottom: 12px;
}
.form-group label {
  display: block;
  font-size: 13px;
  color: var(--text-secondary);
  margin-bottom: 4px;
  font-weight: 500;
}
.context-menu {
  position: fixed;
  background: var(--bg-card);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  box-shadow: 0 4px 12px rgba(0,0,0,0.3);
  z-index: 1000;
  min-width: 160px;
}
.context-item {
  padding: 8px 14px;
  cursor: pointer;
  font-size: 14px;
  border-radius: var(--radius);
  transition: background 0.15s;
}
.context-item:hover {
  background: var(--bg);
}
</style>
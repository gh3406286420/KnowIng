<template>
  <div class="page">
    <div class="page-header">
      <h1 class="page-title">🤖 AI 提取题目</h1>
      <button class="btn btn-primary" @click="showSaveModal = true" :disabled="!extractedQuestions.length">
        💾 保存到文件夹 ({{ extractedQuestions.length }} 题)
      </button>
    </div>

    <div class="extract-layout">
      <!-- Chat panel -->
      <div class="chat-panel card">
        <div class="chat-messages" ref="chatRef">
          <div v-if="!chatMessages.length" class="empty-state" style="padding:40px;">
            <div class="icon">🤖</div>
            <p style="font-size:16px;font-weight:500;">AI 题目提取助手</p>
            <p style="font-size:13px;color:var(--text-muted);margin-top:4px;">
              粘贴包含题目的文本，然后告诉我"提取题目"<br />
              你也可以对提取结果提出修改要求
            </p>
          </div>
          <div
            v-for="(msg, idx) in chatMessages"
            :key="idx"
            class="chat-msg"
            :class="msg.role"
          >
            <div class="msg-label">{{ msg.role === 'user' ? '你' : msg.role === 'tool' ? '🔧' : '🤖' }}</div>
            <div class="msg-content" v-if="msg.role === 'tool'">
              <div class="tool-header" @click="msg._collapsed = !msg._collapsed">
                <span class="tool-toggle">{{ msg._collapsed ? '▶' : '▼' }}</span>
                <span class="tool-badge">{{ msg.tool }}</span>
                <span class="tool-summary" v-if="msg._collapsed">{{ (msg.content || '').slice(0, 60) }}{{ (msg.content || '').length > 60 ? '...' : '' }}</span>
              </div>
              <div class="prose" style="font-size:13px;white-space:pre-wrap;" v-show="!msg._collapsed">{{ msg.content }}</div>
            </div>
            <div class="msg-content prose" v-else v-html="renderMarkdown(msg.content)"></div>
          </div>
          <div v-if="chatLoading" class="chat-msg assistant">
            <div class="msg-label">🤖</div>
            <div class="msg-content">
              <span class="cursor-blink">|</span>
            </div>
          </div>
        </div>
        <div class="chat-input">
          <textarea
            v-model="chatInput"
            class="input"
            rows="3"
            placeholder="粘贴文本并说'提取题目'，或提出修改要求..."
            @keydown.enter.exact.prevent="sendChat"
            :disabled="chatLoading"
          ></textarea>
          <button class="btn btn-primary" @click="sendChat" :disabled="chatLoading || !chatInput.trim()">
            发送
          </button>
        </div>
      </div>

      <!-- Questions preview panel -->
      <div class="questions-panel card">
        <div class="panel-header">
          <h3>问题预览 ({{ extractedQuestions.length }} 题)</h3>
        </div>
        <div v-if="!extractedQuestions.length" class="empty-state" style="padding:32px;">
          <p style="color:var(--text-muted);">等待提取...</p>
        </div>
        <div v-else class="questions-list">
          <div
            v-for="(q, idx) in extractedQuestions"
            :key="idx"
            class="question-card"
          >
            <div class="q-header">
              <span class="badge badge-primary">#{{ idx + 1 }}</span>
              <button class="icon-btn" @click="removeQuestion(idx)" title="删除">🗑️</button>
            </div>
            <div class="q-text">{{ q.question_text }}</div>
            <div v-if="q.answer" class="q-answer">
              <span class="answer-label">答案：</span>{{ q.answer }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Save modal -->
    <div v-if="showSaveModal" class="modal-overlay" @click.self="showSaveModal = false">
      <div class="modal">
        <h3>保存到文件夹</h3>
        <div class="form-group">
          <label>选择目标文件夹</label>
          <select v-model="selectedFolderId" class="select">
            <option v-for="f in allFolders" :key="f.id" :value="f.id">{{ f.name }}</option>
          </select>
        </div>
        <div class="form-group">
          <label>或新建文件夹</label>
          <div style="display:flex;gap:8px;">
            <input v-model="newFolderName" class="input" placeholder="新建文件夹名称" />
            <button class="btn btn-sm btn-primary" @click="createNewFolderAndSave">新建</button>
          </div>
        </div>
        <div class="modal-actions">
          <button class="btn btn-outline" @click="showSaveModal = false">取消</button>
          <button class="btn btn-primary" @click="saveToFolder">保存</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { api } from '../api/index.js'
import { renderMarkdown } from '../utils/markdown.js'

const chatInput = ref('')
const chatMessages = ref([])
const chatLoading = ref(false)
const chatRef = ref(null)
const extractedQuestions = ref([])

const showSaveModal = ref(false)
const allFolders = ref([])
const selectedFolderId = ref(null)
const newFolderName = ref('')

async function sendChat() {
  const text = chatInput.value.trim()
  if (!text || chatLoading.value) return

  chatMessages.value.push({ role: 'user', content: text })
  chatInput.value = ''
  chatLoading.value = true
  await scrollChat()

  try {
    await api.aiExtractChat(
      {
        messages: chatMessages.value.map(m => ({ role: m.role, content: m.content })),
        questions: extractedQuestions.value,
      },
      (chunk) => {
        if (chunk.type === 'content') {
          chatMessages.value.push({ role: 'assistant', content: chunk.content })
        } else if (chunk.type === 'tool') {
          chatMessages.value.push({ role: 'tool', tool: chunk.tool, content: chunk.result })
        } else if (chunk.type === 'questions') {
          extractedQuestions.value = chunk.questions
        }
        scrollChat()
      },
      () => {
        chatLoading.value = false
        scrollChat()
      },
      (err) => {
        chatMessages.value.push({ role: 'assistant', content: '❌ 错误：' + err })
        chatLoading.value = false
        scrollChat()
      }
    )
  } catch (e) {
    chatMessages.value.push({ role: 'assistant', content: '❌ 请求失败：' + e.message })
    chatLoading.value = false
  }
}

function removeQuestion(idx) {
  extractedQuestions.value.splice(idx, 1)
}

async function scrollChat() {
  await nextTick()
  if (chatRef.value) {
    chatRef.value.scrollTop = chatRef.value.scrollHeight
  }
}

async function loadFolders() {
  allFolders.value = await api.getAllFolders()
  if (allFolders.value.length && !selectedFolderId.value) {
    selectedFolderId.value = allFolders.value[0].id
  }
}

async function saveToFolder() {
  if (!selectedFolderId.value) { alert('请选择目标文件夹'); return }
  try {
    const items = extractedQuestions.value.map(q => ({
      folder_id: selectedFolderId.value,
      question_type: 'text',
      question_text: q.question_text || '',
      answer: q.answer || null,
    }))
    await api.batchImport(items)
    alert(`成功导入 ${items.length} 题`)
    showSaveModal.value = false
    extractedQuestions.value = []
    chatMessages.value = []
  } catch (e) {
    alert('保存失败：' + e.message)
  }
}

async function createNewFolderAndSave() {
  if (!newFolderName.value.trim()) return
  const f = await api.createFolder({ name: newFolderName.value.trim() })
  selectedFolderId.value = f.id
  allFolders.value = await api.getAllFolders()
  newFolderName.value = ''
}

onMounted(loadFolders)
</script>

<style scoped>
.extract-layout {
  display: flex;
  gap: 20px;
  height: calc(100vh - 140px);
  overflow: hidden;
}
.chat-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}
.questions-panel {
  width: 360px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}
.panel-header h3 {
  font-size: 15px;
  margin: 0;
}
.chat-messages {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 12px;
}
.chat-msg {
  max-width: 90%;
}
.chat-msg.user {
  align-self: flex-end;
}
.chat-msg.assistant, .chat-msg.tool {
  align-self: flex-start;
}
.msg-label {
  font-size: 11px;
  color: var(--text-muted);
  margin-bottom: 4px;
  font-weight: 500;
}
.chat-msg.user .msg-label {
  text-align: right;
}
.msg-content {
  padding: 10px 14px;
  border-radius: var(--radius);
  background: var(--bg);
  line-height: 1.6;
  font-size: 14px;
}
.chat-msg.user .msg-content {
  background: var(--primary);
  color: white;
}
.chat-msg.tool .msg-content {
  background: var(--bg-card);
  border: 1px solid var(--border);
  font-size: 13px;
}
.tool-header {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  user-select: none;
  padding: 2px 0;
}
.tool-toggle {
  font-size: 10px;
  color: var(--text-muted);
  width: 14px;
  flex-shrink: 0;
  transition: transform 0.15s;
}
.tool-summary {
  font-size: 12px;
  color: var(--text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.tool-badge {
  padding: 2px 8px;
  background: rgba(79, 70, 229, 0.1);
  color: var(--primary-light);
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
  margin-bottom: 6px;
}
.chat-input {
  display: flex;
  gap: 8px;
  align-items: flex-end;
  flex-shrink: 0;
}
.chat-input textarea {
  flex: 1;
  resize: none;
}
.cursor-blink {
  animation: blink 1s infinite;
}
@keyframes blink {
  0%, 50% { opacity: 1; }
  51%, 100% { opacity: 0; }
}
.questions-list {
  overflow-y: auto;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.question-card {
  background: var(--bg);
  border: 1px solid var(--border);
  border-radius: var(--radius);
  padding: 10px;
}
.q-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}
.q-text {
  font-size: 14px;
  line-height: 1.6;
  white-space: pre-wrap;
}
.q-answer {
  margin-top: 6px;
  font-size: 13px;
  color: var(--primary-light);
  line-height: 1.5;
}
.answer-label {
  font-weight: 600;
  font-size: 12px;
  color: var(--text-secondary);
}
.icon-btn {
  background: none;
  border: none;
  cursor: pointer;
  font-size: 14px;
  padding: 2px 4px;
  border-radius: 4px;
  opacity: 0.6;
  transition: opacity 0.15s;
}
.icon-btn:hover { opacity: 1; background: var(--bg-card); }
@media (max-width: 900px) {
  .extract-layout { flex-direction: column; }
  .questions-panel { width: 100%; max-height: 300px; }
}
</style>
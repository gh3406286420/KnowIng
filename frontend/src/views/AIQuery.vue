<template>
  <div class="page">
    <div class="page-header">
      <h1 class="page-title">💬 AI 问答</h1>
      <label class="toggle-label">
        <input type="checkbox" v-model="enableWebSearch" />
        <span class="toggle-text">联网搜索</span>
      </label>
    </div>

    <div class="chat-layout">
      <!-- Messages -->
      <div class="chat-messages card" ref="messagesRef">
        <div v-if="!messages.length" class="empty-state">
          <div class="icon">💬</div>
          <p>向 AI 提问关于题库内容的问题</p>
          <p style="font-size:13px;color:var(--text-muted);">例如：请总结一下所有关于Python的题目</p>
        </div>
        <div v-for="(msg, idx) in messages" :key="idx" class="message" :class="msg.role">
          <div v-if="msg.role === 'assistant'" class="msg-content prose markdown-body" v-html="renderMarkdown(msg.content)"></div>
          <div v-else class="msg-content">{{ msg.content }}</div>
          <div v-if="msg.sources?.length" class="msg-sources">
            <div style="font-weight:500;font-size:13px;margin-bottom:4px;color:var(--text-secondary);">来源：</div>
            <div v-for="(src, si) in msg.sources" :key="si" class="source-item">
              <span v-if="src.type === 'web'" style="color:var(--primary-light);">🌐</span>
              <span v-else>📝</span>
              <span>{{ src.text || src.snippet || `题目 #${src.id}` }}</span>
            </div>
          </div>
        </div>
        <div v-if="loading" class="message assistant">
          <div class="loading-dots"><span>.</span><span>.</span><span>.</span></div>
        </div>
      </div>

      <!-- Input -->
      <div class="chat-input">
        <input
          v-model="queryText"
          class="input"
          placeholder="输入你的问题..."
          @keyup.enter="sendQuery"
          :disabled="loading"
        />
        <button class="btn btn-primary" @click="sendQuery" :disabled="loading || !queryText.trim()">
          发送
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { api } from '../api/index.js'
import { renderMarkdown } from '../utils/markdown.js'

const queryText = ref('')
const messages = ref([])
const loading = ref(false)
const enableWebSearch = ref(false)
const messagesRef = ref(null)

async function sendQuery() {
  const text = queryText.value.trim()
  if (!text || loading.value) return

  messages.value.push({ role: 'user', content: text })
  queryText.value = ''
  loading.value = true

  // Add placeholder message that will be filled by stream
  const msgIdx = messages.value.length
  messages.value.push({ role: 'assistant', content: '', sources: [] })

  try {
    await api.aiQueryStream(
      { query: text, enable_web_search: enableWebSearch.value },
      (chunk) => {
        messages.value[msgIdx].content += chunk
      },
      (sources) => {
        messages.value[msgIdx].sources = sources
      },
      () => {
        loading.value = false
        scrollToBottom()
      },
      (err) => {
        messages.value[msgIdx].content = '❌ ' + err
        loading.value = false
        scrollToBottom()
      }
    )
  } catch (e) {
    if (!messages.value[msgIdx].content) {
      messages.value[msgIdx].content = '❌ ' + (e.message || '请求失败')
    }
    loading.value = false
    scrollToBottom()
  }
}

async function scrollToBottom() {
  await nextTick()
  if (messagesRef.value) {
    messagesRef.value.scrollTop = messagesRef.value.scrollHeight
  }
}
</script>

<style scoped>
.page-header {
  flex-wrap: wrap;
  gap: 12px;
}

.toggle-label {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  user-select: none;
}
.toggle-label input {
  width: 18px;
  height: 18px;
  accent-color: var(--primary);
}
.toggle-text {
  font-size: 14px;
  color: var(--text-secondary);
}

.chat-layout {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 160px);
}
.chat-messages {
  flex: 1;
  overflow-y: auto;
  margin-bottom: 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.message {
  max-width: 85%;
}
.message.user {
  align-self: flex-end;
}
.message.assistant {
  align-self: flex-start;
}
.msg-content {
  padding: 12px 16px;
  border-radius: var(--radius-lg);
  background: var(--bg);
  line-height: 1.6;
}
.message.user .msg-content {
  background: var(--primary);
  color: white;
}
.msg-sources {
  margin-top: 8px;
  padding: 8px 12px;
  background: var(--bg);
  border-radius: var(--radius);
  font-size: 13px;
  color: var(--text-muted);
}
.source-item {
  display: flex;
  align-items: flex-start;
  gap: 4px;
  margin-bottom: 2px;
  word-break: break-all;
}
.chat-input {
  display: flex;
  gap: 8px;
}

.loading-dots span {
  animation: blink 1.4s infinite both;
  font-size: 24px;
  line-height: 1;
}
.loading-dots span:nth-child(2) { animation-delay: 0.2s; }
.loading-dots span:nth-child(3) { animation-delay: 0.4s; }
@keyframes blink {
  0%, 80%, 100% { opacity: 0; }
  40% { opacity: 1; }
}
</style>
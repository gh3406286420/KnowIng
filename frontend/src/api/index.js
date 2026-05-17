const BASE = '/api'

async function request(path, options = {}) {
  const url = `${BASE}${path}`
  const config = {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  }
  if (config.body && typeof config.body === 'object') {
    config.body = JSON.stringify(config.body)
  }
  const res = await fetch(url, config)
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(err.detail || 'Request failed')
  }
  return res.json()
}

export const api = {
  // Folders
  getFolders(parentId = null) {
    const params = parentId != null ? `?parent_id=${parentId}` : ''
    return request(`/folders${params}`)
  },
  getAllFolders() { return request('/folders/all') },
  getFolder(id) { return request(`/folders/${id}`) },
  createFolder(data) { return request('/folders', { method: 'POST', body: data }) },
  updateFolder(id, data) { return request(`/folders/${id}`, { method: 'PUT', body: data }) },
  deleteFolder(id) { return request(`/folders/${id}`, { method: 'DELETE' }) },

  // Questions
  getQuestions(folderId) { return request(`/questions/folder/${folderId}`) },
  getQuestionBriefs(folderId) { return request(`/questions/brief/${folderId}`) },
  getQuestion(id) { return request(`/questions/${id}`) },
  createQuestion(data) { return request('/questions', { method: 'POST', body: data }) },
  updateQuestion(id, data) { return request(`/questions/${id}`, { method: 'PUT', body: data }) },
  deleteQuestion(id) { return request(`/questions/${id}`, { method: 'DELETE' }) },
  batchImport(data) { return request('/questions/batch-import', { method: 'POST', body: data }) },
  shuffleQuestions(folderId) { return request(`/questions/shuffle/${folderId}`, { method: 'POST' }) },
  searchBM25(q, topK = 10) { return request(`/questions/search/bm25?q=${encodeURIComponent(q)}&top_k=${topK}`) },

  // Practice
  recordPractice(data) { return request('/practice/record', { method: 'POST', body: data }) },
  markQuestion(qid, knows) { return request(`/practice/questions/${qid}/mark`, { method: 'POST', body: { knows } }) },
  getDailyStats(days = 365) { return request(`/practice/stats/daily?days=${days}`) },
  getStatsSummary() { return request('/practice/stats/summary') },
  getHeatmap(days = 365, year = null) {
    const params = year != null ? `year=${year}` : `days=${days}`
    return request(`/practice/stats/heatmap?${params}`)
  },
  collectQuestion(qid) { return request(`/practice/collect/${qid}`, { method: 'POST' }) },
  uncollectQuestion(qid) { return request(`/practice/uncollect/${qid}`, { method: 'POST' }) },
  favoriteQuestion(qid) { return request(`/practice/favorite/${qid}`, { method: 'POST' }) },
  unfavoriteQuestion(qid) { return request(`/practice/unfavorite/${qid}`, { method: 'POST' }) },
  resetFolderStatus(fid) { return request(`/practice/reset/${fid}`, { method: 'POST' }) },
  resetQuestionStatus(qid) { return request(`/practice/reset-question/${qid}`, { method: 'POST' }) },

  // AI
  aiAsk(data) { return request('/ai/ask', { method: 'POST', body: data }) },
  aiAskQuestion(qid) { return request(`/ai/ask-question?question_id=${qid}`, { method: 'POST' }) },
  aiAskQuestionStream(qid, onChunk, onDone, onError) {
    const url = `${BASE}/ai/ask-question/stream?question_id=${qid}`
    return fetch(url, { method: 'POST' }).then(async res => {
      if (!res.ok) throw new Error('Stream request failed')
      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const data = line.slice(6)
            if (data === '[DONE]') { onDone?.(); return }
            try {
              const parsed = JSON.parse(data)
              if (parsed.error) { onError?.(parsed.error); return }
              if (parsed.content) onChunk?.(parsed.content)
            } catch (e) { /* skip malformed JSON */ }
          }
        }
      }
      onDone?.()
    }).catch(onError)
  },
  aiExtract(data) { return request('/ai/extract', { method: 'POST', body: data }) },
  aiExtractChat(data, onMessage, onDone, onError) {
    const url = `${BASE}/ai/extract/chat`
    return fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) })
      .then(async res => {
        if (!res.ok) throw new Error('Chat request failed')
        const reader = res.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ''
        while (true) {
          const { done, value } = await reader.read()
          if (done) break
          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const d = line.slice(6)
              if (d === '[DONE]') { onDone?.(); return }
              try {
                const parsed = JSON.parse(d)
                if (parsed.error) { onError?.(parsed.error); return }
                onMessage?.(parsed)
              } catch (e) { /* skip */ }
            }
          }
        }
        onDone?.()
      }).catch(onError)
  },
  aiQuery(data) { return request('/ai/query', { method: 'POST', body: data }) },
  aiQueryStream(data, onChunk, onSources, onDone, onError) {
    const url = `${BASE}/ai/query/stream`
    return fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data) })
      .then(async res => {
        if (!res.ok) throw new Error('Stream request failed')
        const reader = res.body.getReader()
        const decoder = new TextDecoder()
        let buffer = ''
        while (true) {
          const { done, value } = await reader.read()
          if (done) break
          buffer += decoder.decode(value, { stream: true })
          const lines = buffer.split('\n')
          buffer = lines.pop() || ''
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const d = line.slice(6)
              if (d === '[DONE]') { onDone?.(); return }
              try {
                const parsed = JSON.parse(d)
                if (parsed.error) { onError?.(parsed.error); return }
                if (parsed.sources) onSources?.(parsed.sources)
                if (parsed.content) onChunk?.(parsed.content)
              } catch (e) { /* skip */ }
            }
          }
        }
        onDone?.()
      }).catch(onError)
  },

  // Settings
  getSettings() { return request('/settings') },
  updateSettings(data) { return request('/settings', { method: 'PUT', body: data }) },

  // Test
  testStart(folderId) { return request(`/test/start?folder_id=${folderId}`, { method: 'POST' }) },
  testEnd(sessionId) { return request(`/test/end`, { method: 'POST', body: { session_id: sessionId } }) },
  testAnswer(sessionId, questionId, answer) {
    return request('/test/answer', { method: 'POST', body: { session_id: sessionId, question_id: questionId, answer } })
  },
  testResults(sessionId) { return request(`/test/results?session_id=${sessionId}`) },
}
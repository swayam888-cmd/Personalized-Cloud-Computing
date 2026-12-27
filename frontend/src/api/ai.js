/**
 * Local AI Assistant API Module (Sprint 12)
 * =========================================
 * Wraps the optional Ollama-backed endpoints under /api/ai/*.
 */

import api from './client'

export function getAIStatus() {
  return api.get('/api/ai/status')
}

export function askAssistant({ prompt, fileId = null, model = null }) {
  return api.post('/api/ai/chat', {
    prompt,
    file_id: fileId || null,
    model: model || null,
  })
}

export function summarizeFile(fileId, model = null) {
  return api.post(`/api/ai/summarize/${fileId}`, {
    model: model || null,
  })
}

/**
 * AssistantPage — Optional Local AI Assistant (Sprint 12)
 * =======================================================
 * Privacy-first document Q&A and summarization powered by a local Ollama
 * server. Disabled by default until AI_ENABLED=true is set on the backend.
 */

import { useState, useEffect, useCallback } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { listFiles } from '../api/files'
import { getAIStatus, askAssistant, summarizeFile } from '../api/ai'

export default function AssistantPage() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const [status, setStatus] = useState(null)
  const [files, setFiles] = useState([])
  const [selectedFileId, setSelectedFileId] = useState('')
  const [selectedModel, setSelectedModel] = useState('')
  const [prompt, setPrompt] = useState('')
  const [messages, setMessages] = useState([])
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const loadContext = useCallback(async () => {
    try {
      const [statusRes, filesRes] = await Promise.all([
        getAIStatus(),
        listFiles(null),
      ])
      setStatus(statusRes.data)
      if (statusRes.data?.default_model) {
        setSelectedModel(
          statusRes.data.models?.[0] || statusRes.data.default_model,
        )
      }
      setFiles((filesRes.data || []).filter((item) => !item.is_folder))
    } catch {
      setError('Failed to check local AI status')
    }
  }, [])

  useEffect(() => {
    loadContext()
  }, [loadContext])

  const handleAsk = async (e) => {
    e.preventDefault()
    const trimmed = prompt.trim()
    if (!trimmed || submitting) return

    setError('')
    setSubmitting(true)
    const fileId = selectedFileId ? Number(selectedFileId) : null
    const fileObj = files.find((f) => f.id === fileId)

    setMessages((prev) => [
      ...prev,
      { role: 'user', content: trimmed, fileName: fileObj?.name || null },
    ])
    setPrompt('')

    try {
      const res = await askAssistant({
        prompt: trimmed,
        fileId,
        model: selectedModel || null,
      })
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.data.answer,
          model: res.data.model,
          fileName: res.data.file_name,
          truncated: res.data.context_truncated,
          durationMs: res.data.duration_ms,
        },
      ])
    } catch (err) {
      setError(err.response?.data?.detail || 'Local AI request failed')
    } finally {
      setSubmitting(false)
    }
  }

  const handleSummarize = async () => {
    if (!selectedFileId || submitting) return
    setError('')
    setSubmitting(true)
    const fileId = Number(selectedFileId)
    const fileObj = files.find((f) => f.id === fileId)

    setMessages((prev) => [
      ...prev,
      {
        role: 'user',
        content: `Summarize "${fileObj?.name || 'selected file'}"`,
        fileName: fileObj?.name || null,
      },
    ])

    try {
      const res = await summarizeFile(fileId, selectedModel || null)
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.data.answer,
          model: res.data.model,
          fileName: res.data.file_name,
          truncated: res.data.context_truncated,
          durationMs: res.data.duration_ms,
        },
      ])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to summarize document')
    } finally {
      setSubmitting(false)
    }
  }

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const isReady = Boolean(status?.enabled && status?.reachable)

  return (
    <div className="min-h-screen relative overflow-hidden bg-surface-900 text-slate-100">
      <div className="absolute top-[-10%] left-[25%] w-[600px] h-[350px] bg-brand-600/[0.04] rounded-full blur-[130px] pointer-events-none" />

      {/* Nav bar */}
      <nav className="relative z-10 border-b border-surface-600/50 bg-surface-800/80 backdrop-blur-md">
        <div className="max-w-6xl mx-auto px-6 py-3.5 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-b from-brand-500 to-brand-700 border border-brand-400/25 flex items-center justify-center shadow-sm">
              <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24" strokeWidth="1.5">
                <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 15a4.5 4.5 0 0 0 4.5 4.5H18a3.75 3.75 0 0 0 1.332-7.257 3 3 0 0 0-3.758-3.848 5.25 5.25 0 0 0-10.233 2.33A4.502 4.502 0 0 0 2.25 15Z" />
              </svg>
            </div>
            <span className="font-semibold text-white text-sm">Personalized Cloud</span>
          </div>

          <div className="flex items-center gap-2">
            {user?.role === 'admin' && (
              <Link
                to="/admin"
                className="px-3 py-1.5 rounded-lg text-xs font-semibold text-indigo-300 bg-indigo-600/25 hover:bg-indigo-600/40 border border-indigo-500/30 transition-all"
              >
                Admin
              </Link>
            )}
            <Link
              to="/dashboard"
              className="px-4 py-2 rounded-lg text-sm text-slate-400 hover:text-white hover:bg-surface-700/50 transition-all"
            >
              Dashboard
            </Link>
            <Link
              to="/files"
              className="px-4 py-2 rounded-lg text-sm text-slate-400 hover:text-white hover:bg-surface-700/50 transition-all"
            >
              Files
            </Link>
            <Link
              to="/shares"
              className="px-4 py-2 rounded-lg text-sm text-slate-400 hover:text-white hover:bg-surface-700/50 transition-all"
            >
              Shared
            </Link>
            <button
              onClick={handleLogout}
              className="px-4 py-2 rounded-lg text-sm text-slate-400 hover:text-white hover:bg-surface-700/50 transition-all cursor-pointer"
            >
              Sign out
            </button>
          </div>
        </div>
      </nav>

      {/* Main content */}
      <main className="relative z-10 max-w-4xl mx-auto px-6 py-8 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-white">Local AI Assistant</h1>
            <p className="text-sm text-slate-400 mt-1">
              Optional offline document Q&amp;A and summarization powered by Ollama.
            </p>
          </div>
          {status && (
            <span
              className={`self-start px-3 py-1 rounded-full text-xs font-medium border ${
                isReady
                  ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/25'
                  : status.enabled
                    ? 'bg-amber-500/15 text-amber-400 border-amber-500/25'
                    : 'bg-slate-500/15 text-slate-300 border-slate-500/25'
              }`}
            >
              {isReady ? 'Ollama Ready' : status.enabled ? 'Ollama Offline' : 'AI Disabled'}
            </span>
          )}
        </div>

        {status && !isReady && (
          <div className="rounded-xl border border-surface-600/60 bg-surface-800/80 p-4 text-sm text-slate-300 space-y-2">
            <p>{status.detail}</p>
            <p className="text-xs text-slate-400">
              Enable locally with <code className="text-sky-400">AI_ENABLED=true</code> and run Ollama
              (or start Docker with <code className="text-sky-400">AI_ENABLED=true docker compose --profile ai up -d</code>).
            </p>
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300">
            {error}
          </div>
        )}

        {/* Controls */}
        <section className="rounded-2xl border border-surface-600/50 bg-surface-800/70 p-5 space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1.5">
                Attach Document (optional, root text files)
              </label>
              <select
                value={selectedFileId}
                onChange={(e) => setSelectedFileId(e.target.value)}
                className="w-full rounded-lg bg-surface-900 border border-surface-600/60 px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-brand-500"
              >
                <option value="">No document attached</option>
                {files.map((file) => (
                  <option key={file.id} value={file.id}>
                    {file.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1.5">
                Local Model
              </label>
              <select
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
                className="w-full rounded-lg bg-surface-900 border border-surface-600/60 px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-brand-500"
              >
                {(status?.models?.length ? status.models : [status?.default_model || 'llama3.2:3b']).map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              type="button"
              onClick={handleSummarize}
              disabled={!isReady || !selectedFileId || submitting}
              className="px-4 py-2 rounded-lg text-sm font-medium bg-surface-700 hover:bg-surface-600 text-slate-100 border border-surface-600/60 disabled:opacity-40 disabled:cursor-not-allowed transition-all cursor-pointer"
            >
              Summarize Document
            </button>
            <span className="text-xs text-slate-400">
              All prompts and file text remain on your local machine / LAN.
            </span>
          </div>
        </section>

        {/* Conversation */}
        <section className="rounded-2xl border border-surface-600/50 bg-surface-800/70 p-5 space-y-4">
          <div className="space-y-3 min-h-[200px] max-h-[460px] overflow-y-auto pr-1">
            {messages.length === 0 ? (
              <div className="h-[180px] flex items-center justify-center text-sm text-slate-500">
                Ask a question or select a text document to summarize.
              </div>
            ) : (
              messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`rounded-xl px-4 py-3 text-sm whitespace-pre-wrap ${
                    msg.role === 'user'
                      ? 'bg-brand-600/20 border border-brand-500/30 text-slate-100 ml-8'
                      : 'bg-surface-900/90 border border-surface-600/50 text-slate-200 mr-8'
                  }`}
                >
                  {msg.fileName && (
                    <div className="text-xs text-sky-400 mb-1">
                      Document: {msg.fileName}
                      {msg.truncated ? ' (truncated to context limit)' : ''}
                    </div>
                  )}
                  <p>{msg.content}</p>
                  {msg.model && (
                    <div className="text-[11px] text-slate-500 mt-2">
                      {msg.model} · {msg.durationMs} ms
                    </div>
                  )}
                </div>
              ))
            )}
          </div>

          <form onSubmit={handleAsk} className="flex gap-3 pt-2 border-t border-surface-600/40">
            <input
              type="text"
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Ask about your attached document or any topic..."
              disabled={!isReady || submitting}
              className="flex-1 rounded-lg bg-surface-900 border border-surface-600/60 px-3.5 py-2.5 text-sm text-slate-100 placeholder-slate-500 focus:outline-none focus:border-brand-500 disabled:opacity-50"
            />
            <button
              type="submit"
              disabled={!isReady || !prompt.trim() || submitting}
              className="px-5 py-2.5 rounded-lg text-sm font-medium bg-brand-600 hover:bg-brand-500 text-white disabled:opacity-40 disabled:cursor-not-allowed transition-all cursor-pointer"
            >
              {submitting ? 'Thinking...' : 'Ask'}
            </button>
          </form>
        </section>
      </main>
    </div>
  )
}

/**
 * SharedFilePage — Public Share Download Page
 * ============================================
 * This page is accessible WITHOUT authentication.
 * 
 * When someone receives a share link like /s/<token>, they land here.
 * The page shows:
 * - File name, size, and type
 * - Password input (if the file is password-protected)
 * - Download button
 * - Error states for expired/limit-reached links
 *
 * FLOW:
 * 1. Extract the token from the URL
 * 2. Fetch file info via GET /api/public/share/<token>
 * 3. Show file details and download button
 * 4. On download, POST /api/public/share/<token>/download
 */

import { useState, useEffect } from 'react'
import { useParams } from 'react-router-dom'
import { getShareInfo, downloadSharedFile } from '../api/shares'

export default function SharedFilePage() {
  const { token } = useParams()

  const [shareInfo, setShareInfo] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [password, setPassword] = useState('')
  const [downloading, setDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState('')

  useEffect(() => {
    async function fetchInfo() {
      try {
        const res = await getShareInfo(token)
        setShareInfo(res.data)
      } catch (err) {
        const detail = err.response?.data?.detail || 'Share link not found'
        setError(detail)
      } finally {
        setLoading(false)
      }
    }
    fetchInfo()
  }, [token])

  const handleDownload = async () => {
    setDownloadError('')
    setDownloading(true)

    try {
      await downloadSharedFile(
        token,
        shareInfo.file_name,
        shareInfo.is_password_protected ? password : null
      )
    } catch (err) {
      const detail =
        err.response?.data?.detail || 'Download failed. Please try again.'
      setDownloadError(detail)
    } finally {
      setDownloading(false)
    }
  }

  const formatSize = (bytes) => {
    if (bytes === 0) return '0 B'
    const k = 1024
    const sizes = ['B', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i]
  }

  const getFileIcon = (mimeType) => {
    if (!mimeType) return '📄'
    if (mimeType.startsWith('image/')) return '🖼️'
    if (mimeType.startsWith('video/')) return '🎬'
    if (mimeType.startsWith('audio/')) return '🎵'
    if (mimeType === 'application/pdf') return '📕'
    if (mimeType.includes('zip') || mimeType.includes('tar')) return '📦'
    if (mimeType.startsWith('text/') || mimeType.includes('json')) return '📝'
    return '📄'
  }

  // ─── Loading ─────────────────────────────────────────
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="absolute top-[-20%] left-[-10%] w-[500px] h-[500px] bg-brand-600/15 rounded-full blur-[120px] pointer-events-none" />
        <div className="w-8 h-8 border-3 border-brand-400 border-t-transparent rounded-full animate-spin" />
      </div>
    )
  }

  // ─── Error (link not found / revoked) ────────────────
  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center p-6">
        <div className="absolute top-[-20%] left-[-10%] w-[500px] h-[500px] bg-brand-600/15 rounded-full blur-[120px] pointer-events-none" />
        <div className="relative text-center max-w-md">
          <div className="w-20 h-20 mx-auto mb-6 rounded-2xl bg-surface-800/80 border border-surface-600/50 flex items-center justify-center">
            <span className="text-4xl">🔗</span>
          </div>
          <h1 className="text-2xl font-bold text-white mb-3">Link Not Available</h1>
          <p className="text-slate-400">{error}</p>
        </div>
      </div>
    )
  }

  // ─── Expired / Limit Reached ─────────────────────────
  const isUnavailable = shareInfo.is_expired || shareInfo.is_download_limit_reached

  return (
    <div className="min-h-screen flex items-center justify-center p-6 relative">
      {/* Background effects */}
      <div className="absolute top-[-20%] left-[-10%] w-[500px] h-[500px] bg-brand-600/15 rounded-full blur-[120px] pointer-events-none" />
      <div className="absolute bottom-[-20%] right-[-10%] w-[400px] h-[400px] bg-accent-500/10 rounded-full blur-[100px] pointer-events-none" />

      <div className="relative w-full max-w-md">
        {/* Header */}
        <div className="text-center mb-8">
          <div className="w-12 h-12 mx-auto mb-4 rounded-xl bg-gradient-to-br from-brand-500 to-accent-400 flex items-center justify-center">
            <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24" strokeWidth="1.5">
              <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 15a4.5 4.5 0 0 0 4.5 4.5H18a3.75 3.75 0 0 0 1.332-7.257 3 3 0 0 0-3.758-3.848 5.25 5.25 0 0 0-10.233 2.33A4.502 4.502 0 0 0 2.25 15Z" />
            </svg>
          </div>
          <h1 className="text-xl font-bold text-white">Shared File</h1>
          <p className="text-sm text-slate-400 mt-1">Someone shared a file with you</p>
        </div>

        {/* File Card */}
        <div className="bg-surface-800/80 backdrop-blur-xl border border-surface-600/50 rounded-2xl p-6">
          {/* File info */}
          <div className="flex items-center gap-4 mb-6">
            <div className="w-14 h-14 rounded-xl bg-surface-700/50 flex items-center justify-center text-3xl flex-shrink-0">
              {getFileIcon(shareInfo.mime_type)}
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-lg font-semibold text-white truncate">
                {shareInfo.file_name}
              </p>
              <p className="text-sm text-slate-400">
                {formatSize(shareInfo.file_size_bytes)}
                {shareInfo.mime_type && (
                  <span> · {shareInfo.mime_type.split('/')[1]?.toUpperCase()}</span>
                )}
              </p>
            </div>
          </div>

          {/* Status badges */}
          {isUnavailable && (
            <div className="mb-6 bg-danger/10 border border-danger/30 rounded-xl px-4 py-3">
              <p className="text-danger text-sm font-medium">
                {shareInfo.is_expired
                  ? '⏰ This share link has expired'
                  : '📊 Download limit has been reached'}
              </p>
            </div>
          )}

          {/* Password field */}
          {shareInfo.is_password_protected && !isUnavailable && (
            <div className="mb-6">
              <label className="block text-sm text-slate-400 mb-2">
                🔒 This file is password-protected
              </label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter password"
                className="w-full px-4 py-3 rounded-xl bg-surface-700/50 border border-surface-600/50 text-white placeholder-slate-500 outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500/50 transition-all"
                onKeyDown={(e) => e.key === 'Enter' && handleDownload()}
              />
            </div>
          )}

          {/* Download error */}
          {downloadError && (
            <div className="mb-4 bg-danger/10 border border-danger/30 rounded-xl px-4 py-3">
              <p className="text-danger text-sm">{downloadError}</p>
            </div>
          )}

          {/* Download button */}
          <button
            onClick={handleDownload}
            disabled={
              isUnavailable ||
              downloading ||
              (shareInfo.is_password_protected && !password.trim())
            }
            className="w-full px-6 py-3.5 rounded-xl text-sm font-semibold text-white bg-gradient-to-r from-brand-600 to-brand-500 hover:from-brand-500 hover:to-brand-400 transition-all shadow-lg shadow-brand-600/25 cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
          >
            {downloading ? (
              <>
                <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                Downloading...
              </>
            ) : (
              <>
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" strokeWidth="1.5">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5M16.5 12 12 16.5m0 0L7.5 12m4.5 4.5V3" />
                </svg>
                Download File
              </>
            )}
          </button>
        </div>

        {/* Branding */}
        <p className="text-center text-xs text-slate-600 mt-6">
          Shared via Personalized Cloud
        </p>
      </div>
    </div>
  )
}


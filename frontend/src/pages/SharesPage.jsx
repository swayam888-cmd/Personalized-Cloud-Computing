/**
 * SharesPage — Manage Shared Links
 * =================================
 * Shows all share links created by the authenticated user.
 *
 * Features:
 * - List all active and revoked share links
 * - Copy share link to clipboard
 * - Revoke active links (instant access removal)
 * - Delete share links permanently
 * - View download count and expiry status
 */

import { useState, useEffect, useCallback } from 'react'
import { useAuth } from '../context/AuthContext'
import { useNavigate, Link } from 'react-router-dom'
import { listShareLinks, revokeShareLink, deleteShareLink } from '../api/shares'

export default function SharesPage() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const [shares, setShares] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [copiedId, setCopiedId] = useState(null)

  const loadShares = useCallback(async () => {
    try {
      const res = await listShareLinks()
      setShares(res.data)
    } catch {
      setError('Failed to load share links')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadShares()
  }, [loadShares])

  const handleRevoke = async (shareId) => {
    try {
      await revokeShareLink(shareId)
      await loadShares()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to revoke link')
    }
  }

  const handleDelete = async (shareId) => {
    try {
      await deleteShareLink(shareId)
      await loadShares()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to delete link')
    }
  }

  const handleCopy = async (share) => {
    const url = `${window.location.origin}/s/${share.token}`
    try {
      await navigator.clipboard.writeText(url)
    } catch {
      const input = document.createElement('input')
      input.value = url
      document.body.appendChild(input)
      input.select()
      document.execCommand('copy')
      document.body.removeChild(input)
    }
    setCopiedId(share.id)
    setTimeout(() => setCopiedId(null), 2000)
  }

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const formatSize = (bytes) => {
    if (bytes === 0) return '0 B'
    const k = 1024
    const sizes = ['B', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i]
  }

  const isExpired = (share) => {
    if (!share.expires_at) return false
    return new Date(share.expires_at) < new Date()
  }

  const isLimitReached = (share) => {
    if (!share.max_downloads) return false
    return share.download_count >= share.max_downloads
  }

  const getStatusBadge = (share) => {
    if (!share.is_active) {
      return <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-slate-500/15 text-slate-400">Revoked</span>
    }
    if (isExpired(share)) {
      return <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-amber-500/15 text-amber-400">Expired</span>
    }
    if (isLimitReached(share)) {
      return <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-amber-500/15 text-amber-400">Limit Reached</span>
    }
    return <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-emerald-500/15 text-emerald-400">Active</span>
  }

  return (
    <div className="min-h-screen relative overflow-hidden bg-surface-900 text-slate-100">
      {/* Background ambient lighting */}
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
                className="px-3 py-1.5 rounded-lg text-xs font-semibold text-indigo-300 bg-indigo-600/25 hover:bg-indigo-600/40 border border-indigo-500/30 transition-all flex items-center gap-1.5"
              >
                <svg className="w-3.5 h-3.5 text-indigo-400" fill="none" stroke="currentColor" viewBox="0 0 24 24" strokeWidth="1.5">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 12.75 11.25 15 15 9.75m-3-7.036A11.959 11.959 0 0 1 3.598 6 11.99 11.99 0 0 0 3 9.749c0 5.592 3.824 10.29 9 11.623 5.176-1.332 9-6.03 9-11.622 0-1.31-.21-2.571-.598-3.751h-.152c-3.196 0-6.1-1.248-8.25-3.285Z" />
                </svg>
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
              to="/assistant"
              className="px-4 py-2 rounded-lg text-sm text-slate-400 hover:text-white hover:bg-surface-700/50 transition-all"
            >
              AI
            </Link>
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-full bg-brand-600/30 border border-brand-500/30 flex items-center justify-center">
                <span className="text-sm font-semibold text-brand-300">
                  {user.username.charAt(0).toUpperCase()}
                </span>
              </div>
              <span className="text-sm text-slate-300 hidden sm:block">{user.username}</span>
            </div>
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
      <main className="relative z-10 max-w-6xl mx-auto px-6 py-8 animate-fade-in">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-white">Shared Links</h1>
            <p className="text-sm text-slate-400 mt-1">
              Manage files you've shared with others
            </p>
          </div>
          <Link
            to="/files"
            className="px-4 py-2.5 rounded-xl text-sm font-medium text-slate-300 bg-surface-700/50 border border-surface-600/50 hover:bg-surface-700 hover:text-white transition-all flex items-center gap-2"
          >
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" strokeWidth="1.5">
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 15 3 9m0 0 6-6M3 9h12a6 6 0 0 1 0 12h-3" />
            </svg>
            Back to Files
          </Link>
        </div>

        {/* Error */}
        {error && (
          <div className="mb-6 bg-danger/10 border border-danger/30 rounded-xl px-4 py-3 flex items-center justify-between">
            <span className="text-danger text-sm">{error}</span>
            <button onClick={() => setError('')} className="text-danger/60 hover:text-danger cursor-pointer">
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" strokeWidth="2">
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18 18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        )}

        {/* Shares list */}
        {loading ? (
          <div className="space-y-3">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-20 rounded-xl bg-surface-800/50" style={{ background: 'linear-gradient(90deg, rgba(26,34,53,0.5) 25%, rgba(36,48,68,0.5) 50%, rgba(26,34,53,0.5) 75%)', backgroundSize: '200% 100%', animation: 'shimmer 1.5s infinite' }} />
            ))}
          </div>
        ) : shares.length === 0 ? (
          <div className="text-center py-20">
            <div className="w-20 h-20 mx-auto mb-6 rounded-2xl bg-surface-800/80 border border-surface-600/50 flex items-center justify-center">
              <svg className="w-10 h-10 text-slate-600" fill="none" stroke="currentColor" viewBox="0 0 24 24" strokeWidth="1">
                <path strokeLinecap="round" strokeLinejoin="round" d="M7.217 10.907a2.25 2.25 0 1 0 0 2.186m0-2.186c.18.324.283.696.283 1.093s-.103.77-.283 1.093m0-2.186 9.566-5.314m-9.566 7.5 9.566 5.314m0 0a2.25 2.25 0 1 0 3.935 2.186 2.25 2.25 0 0 0-3.935-2.186Zm0-12.814a2.25 2.25 0 1 0 3.933-2.185 2.25 2.25 0 0 0-3.933 2.185Z" />
              </svg>
            </div>
            <h3 className="text-lg font-semibold text-white mb-2">No shared files yet</h3>
            <p className="text-slate-400 mb-6 max-w-sm mx-auto">
              Share a file from the Files page to create your first share link.
            </p>
            <Link
              to="/files"
              className="inline-flex px-4 py-2.5 rounded-xl text-sm font-medium text-white bg-brand-600 hover:bg-brand-500 transition-all shadow-sm"
            >
              Go to Files
            </Link>
          </div>
        ) : (
          <div className="space-y-3">
            {shares.map((share) => (
              <div
                key={share.id}
                className="bg-surface-800/80 backdrop-blur-xl border border-surface-600/50 rounded-xl p-4 hover:bg-surface-800 transition-all"
              >
                <div className="flex items-center gap-4">
                  {/* File info */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <p className="text-sm font-medium text-white truncate">{share.file_name}</p>
                      {getStatusBadge(share)}
                    </div>
                    <div className="flex items-center gap-3 text-xs text-slate-500 flex-wrap">
                      <span>{formatSize(share.file_size_bytes)}</span>
                      <span>·</span>
                      <span>{share.download_count} download{share.download_count !== 1 ? 's' : ''}{share.max_downloads ? ` / ${share.max_downloads}` : ''}</span>
                      <span>·</span>
                      <span>Created {new Date(share.created_at).toLocaleDateString()}</span>
                      {share.is_password_protected && (
                        <>
                          <span>·</span>
                          <span>🔒 Password</span>
                        </>
                      )}
                      {share.expires_at && (
                        <>
                          <span>·</span>
                          <span>⏰ {isExpired(share) ? 'Expired' : `Expires ${new Date(share.expires_at).toLocaleDateString()}`}</span>
                        </>
                      )}
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="flex items-center gap-1 flex-shrink-0">
                    {share.is_active && (
                      <button
                        onClick={() => handleCopy(share)}
                        className="px-3 py-1.5 rounded-lg text-xs font-medium text-brand-300 bg-brand-600/15 hover:bg-brand-600/30 transition-all cursor-pointer"
                      >
                        {copiedId === share.id ? '✓ Copied' : 'Copy Link'}
                      </button>
                    )}
                    {share.is_active && (
                      <button
                        onClick={() => handleRevoke(share.id)}
                        className="p-2 rounded-lg text-slate-400 hover:text-amber-400 hover:bg-amber-500/10 transition-all cursor-pointer"
                        title="Revoke link"
                      >
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" strokeWidth="1.5">
                          <path strokeLinecap="round" strokeLinejoin="round" d="M18.364 18.364A9 9 0 0 0 5.636 5.636m12.728 12.728A9 9 0 0 1 5.636 5.636m12.728 12.728L5.636 5.636" />
                        </svg>
                      </button>
                    )}
                    <button
                      onClick={() => handleDelete(share.id)}
                      className="p-2 rounded-lg text-slate-400 hover:text-danger hover:bg-danger/10 transition-all cursor-pointer"
                      title="Delete link"
                    >
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" strokeWidth="1.5">
                        <path strokeLinecap="round" strokeLinejoin="round" d="m14.74 9-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 0 1-2.244 2.077H8.084a2.25 2.25 0 0 1-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 0 0-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 0 1 3.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 0 0-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 0 0-7.5 0" />
                      </svg>
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}


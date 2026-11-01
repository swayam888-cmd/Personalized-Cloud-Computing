/**
 * Shares API Client
 * =================
 * Wrapper functions for all file sharing API endpoints.
 *
 * Two groups:
 * 1. Authenticated endpoints (/api/shares/...) — for the file owner
 * 2. Public endpoints (/api/public/share/...) — for anonymous recipients
 */

import api from './client'

// ═══════════════════════════════════════════════════════════
// Authenticated Owner Endpoints
// ═══════════════════════════════════════════════════════════

/**
 * Create a new share link for a file.
 * @param {number} fileId - ID of the file to share
 * @param {object} [options] - Optional sharing settings
 * @param {string} [options.password] - Password to protect the link
 * @param {number} [options.expires_in_hours] - Hours until expiry
 * @param {number} [options.max_downloads] - Max download count
 */
export function createShareLink(fileId, options = {}) {
  return api.post('/api/shares/', {
    file_id: fileId,
    password: options.password || null,
    expires_in_hours: options.expires_in_hours || null,
    max_downloads: options.max_downloads || null,
  })
}

/**
 * List all share links created by the current user.
 */
export function listShareLinks() {
  return api.get('/api/shares/')
}

/**
 * Revoke a share link (make it inactive but keep history).
 * @param {number} shareId
 */
export function revokeShareLink(shareId) {
  return api.patch(`/api/shares/${shareId}/revoke`)
}

/**
 * Permanently delete a share link.
 * @param {number} shareId
 */
export function deleteShareLink(shareId) {
  return api.delete(`/api/shares/${shareId}`)
}

// ═══════════════════════════════════════════════════════════
// Public Endpoints (no auth required)
// ═══════════════════════════════════════════════════════════

/**
 * Get public info about a shared file.
 * @param {string} token - Share link token
 */
export function getShareInfo(token) {
  return api.get(`/api/public/share/${token}`)
}

/**
 * Download a shared file (public, with optional password).
 * @param {string} token - Share link token
 * @param {string} fileName - Original filename for the download
 * @param {string|null} [password] - Password if the link is protected
 */
export async function downloadSharedFile(token, fileName, password = null) {
  const response = await api.post(
    `/api/public/share/${token}/download`,
    { password },
    { responseType: 'blob' }
  )

  // Trigger browser download
  const url = window.URL.createObjectURL(new Blob([response.data]))
  const link = document.createElement('a')
  link.href = url
  link.setAttribute('download', fileName)
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.URL.revokeObjectURL(url)
}


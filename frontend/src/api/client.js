/**
 * API Client
 * ==========
 * A configured Axios instance for making HTTP requests to the backend.
 *
 * WHY AXIOS INSTEAD OF FETCH?
 * - Automatic JSON parsing (no need to call response.json())
 * - Request/response interceptors (we use this to attach the JWT token)
 * - Better error handling (throws on non-2xx status codes)
 * - Cleaner syntax for setting headers
 *
 * HOW THE TOKEN INTERCEPTOR WORKS:
 * Before every request, the interceptor checks localStorage for a token.
 * If found, it automatically adds "Authorization: Bearer <token>" to the
 * request headers. This means components don't need to worry about
 * auth headers — it's handled in one place.
 *
 * SPRINT 5 — LAN-AWARE BASE URL:
 * Instead of hardcoding "http://localhost:8000", we now dynamically
 * resolve the API URL based on how the user accessed the frontend.
 *
 * WHY?
 * When a user on another device opens http://192.168.1.42:5173,
 * the frontend needs to call http://192.168.1.42:8000 — NOT localhost.
 * "localhost" on their device would point to THEIR machine, not the server.
 *
 * HOW IT WORKS:
 * 1. If VITE_API_URL env var is set → use that (manual override)
 * 2. Otherwise → use window.location.hostname (the same IP/host
 *    the user typed to reach the frontend) with port 8000
 *
 * This means:
 * - From the server itself: browser at localhost:5173 → API at localhost:8000 ✅
 * - From a phone on LAN:   browser at 192.168.1.42:5173 → API at 192.168.1.42:8000 ✅
 * - No configuration needed — it just works.
 */

import axios from 'axios'

/**
 * Resolve the backend API base URL dynamically.
 *
 * Priority:
 * 1. VITE_API_URL environment variable (set in .env or at build time)
 *    - Pass "relative" (or "/" / "") to force same-origin requests through
 *      a reverse proxy (used by the Docker Nginx production image).
 * 2. In development (Vite dev server), use relative URL via Vite /api proxy
 * 3. Fallback for standalone production preview: same hostname, port 8000
 */
export function resolveApiUrl(
  envUrl = import.meta.env.VITE_API_URL,
  isDev = import.meta.env.DEV,
  loc = typeof window !== 'undefined' ? window.location : undefined,
) {
  // 1. Check for manual override via environment variable
  if (envUrl !== undefined) {
    if (envUrl === '' || envUrl === '/' || envUrl === 'relative') {
      return ''
    }
    return envUrl.replace(/\/+$/, '')
  }

  // 2. In development (Vite dev server), use relative URL (empty string).
  // Vite proxies all /api requests directly to backend (http://127.0.0.1:8000).
  // This eliminates:
  // - Cross-origin (CORS) preflight blocks on mobile
  // - Firewall/network port 8000 access restrictions
  // - IP/hostname mismatches (e.g. .local vs LAN IP)
  if (isDev) {
    return ''
  }

  // 3. Fallback for production preview
  if (loc) {
    const protocol = loc.protocol
    const hostname = loc.hostname
    return `${protocol}//${hostname}:8000`
  }

  return 'http://127.0.0.1:8000'
}

const API_URL = resolveApiUrl()

// Create a configured Axios instance
const api = axios.create({
  baseURL: API_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// ─── Request Interceptor ────────────────────────────────
// Runs BEFORE every request — attaches the JWT token if we have one
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// ─── Response Interceptor ───────────────────────────────
// Runs AFTER every response — handles errors globally
api.interceptors.response.use(
  (response) => response,
  (error) => {
    // If we get a 401, the token is expired or invalid
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token')
      // If we're not already on the login page, redirect there
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }

    // Network error — server unreachable (LAN connectivity issue)
    if (!error.response && error.code === 'ERR_NETWORK') {
      console.error(
        `[Cloud API] Cannot reach server at ${API_URL}. ` +
        `If accessing via LAN, ensure the backend is running with HOST=0.0.0.0`
      )
    }

    return Promise.reject(error)
  }
)

export { API_URL }
export default api

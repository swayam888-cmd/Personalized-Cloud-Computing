/**
 * LoginPage — User sign-in form
 * ==============================
 * A premium dark-mode login page with email/password fields.
 *
 * KEY CONCEPTS:
 * - Controlled inputs: React state drives the input values
 * - Form submission: calls useAuth().login() which hits the backend
 * - Error handling: displays API error messages to the user
 * - Navigation: redirects to /dashboard on success
 */

import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function LoginPage() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const { login } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault() // Prevent the browser's default form submission
    setError('')
    setLoading(true)

    try {
      await login(email, password)
      navigate('/dashboard') // Success → go to dashboard
    } catch (err) {
      // Extract error message from the API response
      const message =
        err.response?.data?.detail ||
        (!err.response || err.code === 'ERR_NETWORK'
          ? 'Cannot connect to backend server. Ensure the server is running on the LAN.'
          : 'Login failed. Please try again.')
      setError(message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4 relative overflow-hidden bg-surface-900">
      {/* Background ambient lighting */}
      <div className="absolute top-[-10%] left-[25%] w-[600px] h-[350px] bg-brand-600/[0.04] rounded-full blur-[130px] pointer-events-none" />

      <div className="relative z-10 w-full max-w-md animate-fade-in">
        {/* Header */}
        <div className="text-center mb-8">
          <Link to="/" className="inline-block">
            <div className="mx-auto mb-4 w-12 h-12 rounded-xl bg-gradient-to-b from-brand-500 to-brand-700 border border-brand-400/25 flex items-center justify-center shadow-sm">
              <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24" strokeWidth="1.5">
                <path strokeLinecap="round" strokeLinejoin="round" d="M2.25 15a4.5 4.5 0 0 0 4.5 4.5H18a3.75 3.75 0 0 0 1.332-7.257 3 3 0 0 0-3.758-3.848 5.25 5.25 0 0 0-10.233 2.33A4.502 4.502 0 0 0 2.25 15Z" />
              </svg>
            </div>
          </Link>
          <h1 className="text-2xl font-bold text-white tracking-tight">Welcome back</h1>
          <p className="text-slate-400 text-sm mt-1">Sign in to your private cloud</p>
        </div>

        {/* Form card */}
        <div className="bg-surface-800/80 backdrop-blur-md border border-surface-600/50 rounded-2xl p-8 shadow-sm">
          <form onSubmit={handleSubmit} className="space-y-5" id="login-form">
            {/* Error message */}
            {error && (
              <div className="bg-danger/10 border border-danger/30 rounded-xl px-4 py-3 text-danger text-sm">
                {error}
              </div>
            )}

            {/* Email field */}
            <div>
              <label htmlFor="login-email" className="block text-sm font-medium text-slate-300 mb-1.5">
                Email
              </label>
              <input
                id="login-email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                placeholder="you@example.com"
                className="w-full px-4 py-3 rounded-xl bg-surface-700/50 border border-surface-600/50 text-white placeholder-slate-500 outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500/50 transition-all"
              />
            </div>

            {/* Password field */}
            <div>
              <label htmlFor="login-password" className="block text-sm font-medium text-slate-300 mb-1.5">
                Password
              </label>
              <input
                id="login-password"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                placeholder="••••••••"
                className="w-full px-4 py-3 rounded-xl bg-surface-700/50 border border-surface-600/50 text-white placeholder-slate-500 outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500/50 transition-all"
              />
            </div>

            {/* Submit button */}
            <button
              type="submit"
              id="login-submit"
              disabled={loading}
              className="w-full py-3 rounded-xl bg-brand-600 hover:bg-brand-500 text-white font-medium transition-all disabled:opacity-50 disabled:cursor-not-allowed shadow-sm cursor-pointer"
            >
              {loading ? (
                <span className="flex items-center justify-center gap-2">
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Signing in...
                </span>
              ) : (
                'Sign In'
              )}
            </button>
          </form>
        </div>

        {/* Footer link */}
        <p className="text-center mt-6 text-sm text-slate-400">
          Don't have an account?{' '}
          <Link
            to="/signup"
            className="text-brand-400 hover:text-brand-300 transition-colors font-medium"
          >
            Create one
          </Link>
        </p>
      </div>
    </div>
  )
}

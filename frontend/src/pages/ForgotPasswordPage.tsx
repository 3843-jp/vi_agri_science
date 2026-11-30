import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Sprout } from 'lucide-react'
import { authApi } from '../api/auth'
import { extractErrorMessage } from '../api/axios'

export function ForgotPasswordPage() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setMessage(null)
    setIsSubmitting(true)
    try {
      const response = await authApi.requestPasswordReset(email)
      setMessage(response.detail)
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-brand-950 px-4">
      <div className="w-full max-w-sm rounded-2xl bg-surface p-7 shadow-xl">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-700">
            <Sprout className="h-5 w-5 text-white" />
          </div>
          <p className="font-semibold text-ink-900">VI AGRI SCIENCE</p>
        </div>
        <h1 className="text-xl font-semibold text-ink-900">Forgot password</h1>
        <p className="mt-1 text-sm text-ink-500">Enter your registered email address.</p>
        <form onSubmit={handleSubmit} className="mt-6">
          <label htmlFor="reset-email" className="mb-1.5 block text-sm font-medium text-ink-700">Email address</label>
          <input
            id="reset-email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            className="w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
          />
          {message && <p className="mt-4 rounded-lg bg-status-success/10 px-3 py-2 text-sm text-status-success">{message}</p>}
          {error && <p className="mt-4 rounded-lg bg-status-danger/10 px-3 py-2 text-sm text-status-danger">{error}</p>}
          <button
            type="submit"
            disabled={isSubmitting}
            className="mt-4 w-full rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
          >
            {isSubmitting ? 'Sending…' : 'Send reset link'}
          </button>
        </form>
        <button type="button" onClick={() => navigate('/login')} className="mt-5 w-full text-sm font-medium text-brand-700">
          Back to login
        </button>
      </div>
    </div>
  )
}

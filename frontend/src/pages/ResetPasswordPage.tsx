import { useState, type FormEvent } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { Eye, EyeOff, Sprout } from 'lucide-react'
import { authApi } from '../api/auth'
import { extractErrorMessage } from '../api/axios'

export function ResetPasswordPage() {
  const { uid = '', token = '' } = useParams()
  const navigate = useNavigate()
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setMessage(null)
    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }
    setIsSubmitting(true)
    try {
      const response = await authApi.confirmPasswordReset(uid, token, password, confirmPassword)
      setMessage(response.detail)
      window.setTimeout(() => navigate('/login', { replace: true }), 1200)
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
        <h1 className="text-xl font-semibold text-ink-900">Reset password</h1>
        <form onSubmit={handleSubmit} className="mt-6 flex flex-col gap-4">
          {([
            ['password', 'New password', password, setPassword],
            ['confirmPassword', 'Confirm new password', confirmPassword, setConfirmPassword],
          ] as const).map(([field, label, value, setValue]) => (
            <div key={field}>
              <label htmlFor={field} className="mb-1.5 block text-sm font-medium text-ink-700">{label}</label>
              <div className="relative">
                <input
                  id={field}
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  required
                  value={value}
                  onChange={(event) => setValue(event.target.value)}
                  className="w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 pr-11 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                />
                {field === 'password' && (
                  <button
                    type="button"
                    onClick={() => setShowPassword((current) => !current)}
                    className="absolute inset-y-0 right-0 flex items-center px-3 text-ink-300"
                    aria-label={showPassword ? 'Hide passwords' : 'Show passwords'}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                )}
              </div>
            </div>
          ))}
          {message && <p className="rounded-lg bg-status-success/10 px-3 py-2 text-sm text-status-success">{message}</p>}
          {error && <p className="rounded-lg bg-status-danger/10 px-3 py-2 text-sm text-status-danger">{error}</p>}
          <button
            type="submit"
            disabled={isSubmitting || !!message}
            className="rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-60"
          >
            {isSubmitting ? 'Resetting…' : 'Reset password'}
          </button>
        </form>
        <button type="button" onClick={() => navigate('/login')} className="mt-5 w-full text-sm font-medium text-brand-700">
          Back to login
        </button>
      </div>
    </div>
  )
}

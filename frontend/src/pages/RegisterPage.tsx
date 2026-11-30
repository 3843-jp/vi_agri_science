import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, Sprout } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'
import { extractErrorMessage } from '../api/axios'

export function RegisterPage() {
  const { register, isAuthenticated } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({
    first_name: '',
    last_name: '',
    username: '',
    email: '',
    phone: '',
    password: '',
    confirm_password: '',
  })
  const [showPassword, setShowPassword] = useState(false)
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (isAuthenticated) return <Navigate to="/dashboard" replace />

  function update(field: keyof typeof form, value: string) {
    setForm((current) => ({ ...current, [field]: value }))
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    if (form.password !== form.confirm_password) {
      setError('Passwords do not match.')
      return
    }
    if (form.password.length < 8) {
      setError('Password must be at least 8 characters.')
      return
    }

    setIsSubmitting(true)
    try {
      await register(form)
      navigate('/dashboard', { replace: true })
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setIsSubmitting(false)
    }
  }

  const inputClass = 'w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 text-sm text-ink-900 outline-none transition focus:border-brand-500 focus:ring-2 focus:ring-brand-100'

  return (
    <div className="flex min-h-screen items-center justify-center bg-brand-950 px-4 py-10">
      <div className="w-full max-w-xl rounded-2xl border border-white/10 bg-surface p-6 shadow-xl sm:p-8">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-700">
            <Sprout className="h-5 w-5 text-white" />
          </div>
          <div>
            <p className="font-semibold text-ink-900">VI AGRI SCIENCE</p>
            <p className="text-xs text-ink-500">Create your account</p>
          </div>
        </div>

        <h1 className="text-xl font-semibold text-ink-900">Create account</h1>
        <form onSubmit={handleSubmit} className="mt-6 grid gap-4 sm:grid-cols-2">
          {([
            ['first_name', 'First name', 'given-name'],
            ['last_name', 'Last name', 'family-name'],
            ['username', 'Username', 'username'],
            ['email', 'Email address', 'email'],
            ['phone', 'Phone number', 'tel'],
          ] as const).map(([field, label, autoComplete]) => (
            <div key={field}>
              <label htmlFor={field} className="mb-1.5 block text-sm font-medium text-ink-700">{label}</label>
              <input
                id={field}
                type={field === 'email' ? 'email' : 'text'}
                autoComplete={autoComplete}
                required
                value={form[field]}
                onChange={(event) => update(field, event.target.value)}
                className={inputClass}
              />
            </div>
          ))}

          {([
            ['password', 'Password'],
            ['confirm_password', 'Confirm password'],
          ] as const).map(([field, label]) => (
            <div key={field}>
              <label htmlFor={field} className="mb-1.5 block text-sm font-medium text-ink-700">{label}</label>
              <div className="relative">
                <input
                  id={field}
                  type={showPassword ? 'text' : 'password'}
                  autoComplete={field === 'password' ? 'new-password' : 'new-password'}
                  required
                  value={form[field]}
                  onChange={(event) => update(field, event.target.value)}
                  className={`${inputClass} pr-11`}
                />
                {field === 'password' && (
                  <button
                    type="button"
                    onClick={() => setShowPassword((value) => !value)}
                    className="absolute inset-y-0 right-0 flex items-center px-3 text-ink-300"
                    aria-label={showPassword ? 'Hide passwords' : 'Show passwords'}
                  >
                    {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                )}
              </div>
            </div>
          ))}

          {error && (
            <p className="sm:col-span-2 rounded-lg bg-status-danger/10 px-3 py-2 text-sm text-status-danger">{error}</p>
          )}

          <button
            type="submit"
            disabled={isSubmitting}
            className="sm:col-span-2 mt-1 rounded-xl bg-brand-700 px-4 py-2.5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSubmitting ? 'Creating account…' : 'Create account'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-ink-500">
          Already have an account?{' '}
          <button type="button" onClick={() => navigate('/login')} className="font-semibold text-brand-700">
            Back to login
          </button>
        </p>
      </div>
    </div>
  )
}

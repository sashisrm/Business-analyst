import { useState, useEffect, FormEvent } from 'react'
import { useAuth } from '../../api/auth'
import { GitBranch, RefreshCw, Loader, ChevronDown, ChevronUp, Trash2, CheckCircle, XCircle } from 'lucide-react'

interface RepoStatus {
  configured: boolean
  repo_url?: string
  branch?: string
  code_file_count?: number
  cloned?: boolean
  last_synced_at?: string
}

interface Props {
  projectId: number
}

export default function RepoPanel({ projectId }: Props) {
  const { token } = useAuth()
  const [status, setStatus] = useState<RepoStatus | null>(null)
  const [expanded, setExpanded] = useState(false)
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [syncing, setSyncing] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [repoUrl, setRepoUrl] = useState('')
  const [branch, setBranch] = useState('main')

  useEffect(() => {
    loadStatus()
  }, [projectId, token])

  async function loadStatus() {
    if (!token) return
    setLoading(true)
    try {
      const res = await fetch(`/api/knowledge/${projectId}/repo`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      const data = await res.json()
      setStatus(data)
      if (data.configured) {
        setRepoUrl(data.repo_url || '')
        setBranch(data.branch || 'main')
      }
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  async function handleConnect(e: FormEvent) {
    e.preventDefault()
    if (!token) return
    setSaving(true)
    setError('')
    setSuccess('')
    try {
      const res = await fetch(`/api/knowledge/${projectId}/repo`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ repo_url: repoUrl.trim(), branch: branch.trim() }),
      })
      const data = await res.json()
      if (!res.ok) {
        setError(data.detail || 'Failed to connect repository')
      } else {
        setSuccess(`Cloned — ${data.code_file_count} code files`)
        await loadStatus()
        setExpanded(false)
      }
    } catch {
      setError('Network error')
    } finally {
      setSaving(false)
    }
  }

  async function handleSync() {
    if (!token) return
    setSyncing(true)
    try {
      const res = await fetch(`/api/knowledge/${projectId}/repo/sync`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
      })
      const data = await res.json()
      if (res.ok) {
        setSuccess(`Synced — ${data.code_file_count} code files`)
        await loadStatus()
      }
    } catch {
      setError('Sync failed')
    } finally {
      setSyncing(false)
    }
  }

  async function handleDisconnect() {
    if (!token || !confirm('Disconnect and delete this repository?')) return
    await fetch(`/api/knowledge/${projectId}/repo`, {
      method: 'DELETE',
      headers: { Authorization: `Bearer ${token}` },
    })
    setStatus({ configured: false })
    setRepoUrl('')
    setSuccess('')
  }

  return (
    <div className="mb-4">
      <div
        className="flex items-center justify-between cursor-pointer mb-2"
        onClick={() => setExpanded((v) => !v)}
      >
        <h2 className="text-xs font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-2">
          <GitBranch size={12} />
          Code Repository
        </h2>
        <div className="flex items-center gap-2">
          {loading ? (
            <Loader size={12} className="text-gray-500 animate-spin" />
          ) : status?.configured ? (
            <CheckCircle size={13} className="text-green-400" />
          ) : (
            <XCircle size={13} className="text-gray-600" />
          )}
          {expanded ? <ChevronUp size={13} className="text-gray-500" /> : <ChevronDown size={13} className="text-gray-500" />}
        </div>
      </div>

      {/* Status badge */}
      {status?.configured && !expanded && (
        <div className="flex items-center justify-between px-3 py-2 bg-gray-900 border border-gray-800 rounded-xl">
          <div className="min-w-0 flex-1">
            <p className="text-xs font-medium text-white truncate">{status.repo_url?.replace(/^https?:\/\//, '')}</p>
            <p className="text-xs text-gray-500">{status.code_file_count} files · {status.branch}</p>
          </div>
          <div className="flex gap-2 ml-2 shrink-0">
            <button
              onClick={(e) => { e.stopPropagation(); handleSync() }}
              disabled={syncing}
              className="text-xs text-gray-500 hover:text-blue-400 transition-colors"
              title="Pull latest"
            >
              {syncing ? <Loader size={11} className="animate-spin" /> : <RefreshCw size={11} />}
            </button>
            <button
              onClick={(e) => { e.stopPropagation(); handleDisconnect() }}
              className="text-xs text-gray-500 hover:text-red-400 transition-colors"
              title="Disconnect"
            >
              <Trash2 size={11} />
            </button>
          </div>
        </div>
      )}

      {/* Success / error */}
      {success && !expanded && (
        <p className="text-xs text-green-400 mt-1 px-1">{success}</p>
      )}

      {/* Config form */}
      {expanded && (
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-4">
          {error && (
            <p className="text-xs text-red-400 mb-3 bg-red-900/20 border border-red-800 rounded-lg px-3 py-2">
              {error}
            </p>
          )}
          {success && (
            <p className="text-xs text-green-400 mb-3 bg-green-900/20 border border-green-800 rounded-lg px-3 py-2">
              ✅ {success}
            </p>
          )}
          <form onSubmit={handleConnect} className="space-y-3">
            <div>
              <label className="block text-xs text-gray-500 mb-1">Git Repository URL</label>
              <input
                type="url"
                value={repoUrl}
                onChange={(e) => setRepoUrl(e.target.value)}
                required
                placeholder="https://github.com/org/repo"
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-xs placeholder-gray-600 focus:outline-none focus:border-blue-500 font-mono"
              />
            </div>
            <div>
              <label className="block text-xs text-gray-500 mb-1">Branch</label>
              <input
                type="text"
                value={branch}
                onChange={(e) => setBranch(e.target.value)}
                placeholder="main"
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-xs placeholder-gray-600 focus:outline-none focus:border-blue-500 font-mono"
              />
            </div>
            <div className="flex gap-2 pt-1">
              <button
                type="submit"
                disabled={saving}
                className="flex-1 flex items-center justify-center gap-1.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-semibold py-2 rounded-lg transition-colors"
              >
                {saving ? <Loader size={12} className="animate-spin" /> : <GitBranch size={12} />}
                {saving ? 'Cloning...' : 'Clone & Analyse'}
              </button>
              <button
                type="button"
                onClick={() => setExpanded(false)}
                className="px-3 text-xs text-gray-400 hover:text-white bg-gray-800 hover:bg-gray-700 rounded-lg transition-colors"
              >
                Cancel
              </button>
            </div>
          </form>
          <p className="mt-3 text-xs text-gray-600 leading-relaxed">
            After connecting, ask: <span className="italic">"What code is impacted if we add MFA to the login flow?"</span>
          </p>
        </div>
      )}

      {!status?.configured && !expanded && (
        <button
          onClick={() => setExpanded(true)}
          className="w-full text-xs text-gray-500 hover:text-blue-400 bg-gray-900 hover:bg-gray-800 border border-dashed border-gray-700 hover:border-blue-700 rounded-xl px-3 py-2.5 transition-all"
        >
          + Connect Git Repository
        </button>
      )}
    </div>
  )
}

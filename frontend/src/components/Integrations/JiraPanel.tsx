import { useState, useEffect, FormEvent } from 'react'
import { useAuth } from '../../api/auth'
import {
  Link, CheckCircle, XCircle, Loader, ChevronDown, ChevronUp,
  RefreshCw, ExternalLink,
} from 'lucide-react'

interface JiraStatus {
  configured: boolean
  jira_url?: string
  jira_email?: string
  project_key?: string
  alm_type?: string
}

interface Props {
  projectId: number
}

export default function JiraPanel({ projectId }: Props) {
  const { token } = useAuth()
  const [status, setStatus] = useState<JiraStatus | null>(null)
  const [expanded, setExpanded] = useState(false)
  const [loading, setLoading] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  // form fields
  const [jiraUrl, setJiraUrl] = useState('')
  const [jiraEmail, setJiraEmail] = useState('')
  const [apiToken, setApiToken] = useState('')
  const [projectKey, setProjectKey] = useState('')
  const [almType, setAlmType] = useState('jira')

  useEffect(() => {
    loadStatus()
  }, [projectId, token])

  async function loadStatus() {
    if (!token) return
    setLoading(true)
    try {
      const res = await fetch(`/api/integrations/${projectId}/jira`, {
        headers: { Authorization: `Bearer ${token}` },
      })
      const data = await res.json()
      setStatus(data)
      if (data.configured) {
        setJiraUrl(data.jira_url || '')
        setJiraEmail(data.jira_email || '')
        setProjectKey(data.project_key || '')
        setAlmType(data.alm_type || 'jira')
      }
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  async function handleSave(e: FormEvent) {
    e.preventDefault()
    if (!token) return
    setSaving(true)
    setError('')
    setSuccess('')
    try {
      const res = await fetch(`/api/integrations/${projectId}/jira`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({
          jira_url: jiraUrl.trim(),
          jira_email: jiraEmail.trim(),
          api_token: apiToken.trim(),
          project_key: projectKey.trim().toUpperCase(),
          alm_type: almType,
        }),
      })
      const data = await res.json()
      if (!res.ok) {
        setError(data.detail || 'Connection failed')
      } else {
        setSuccess(`Connected to ${data.project_name || projectKey} (${data.project_key})`)
        setApiToken('')
        await loadStatus()
        setExpanded(false)
      }
    } catch (e) {
      setError('Network error — check your JIRA URL')
    } finally {
      setSaving(false)
    }
  }

  async function handleDisconnect() {
    if (!token || !confirm('Disconnect JIRA from this project?')) return
    await fetch(`/api/integrations/${projectId}/jira`, {
      method: 'DELETE',
      headers: { Authorization: `Bearer ${token}` },
    })
    setStatus({ configured: false })
    setSuccess('')
    setJiraUrl('')
    setJiraEmail('')
    setProjectKey('')
    setApiToken('')
  }

  return (
    <div className="mb-5">
      <div
        className="flex items-center justify-between cursor-pointer mb-3"
        onClick={() => setExpanded((v) => !v)}
      >
        <h2 className="text-xs font-semibold text-gray-500 uppercase tracking-wider flex items-center gap-2">
          <Link size={12} />
          JIRA / ALM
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
          <div>
            <p className="text-xs font-medium text-white">{status.project_key}</p>
            <p className="text-xs text-gray-500 truncate">{status.jira_url}</p>
          </div>
          <div className="flex gap-2">
            <button
              onClick={() => setExpanded(true)}
              className="text-xs text-gray-500 hover:text-blue-400 transition-colors"
              title="Edit"
            >
              Edit
            </button>
            <button
              onClick={handleDisconnect}
              className="text-xs text-gray-500 hover:text-red-400 transition-colors"
              title="Disconnect"
            >
              Disconnect
            </button>
          </div>
        </div>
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

          <form onSubmit={handleSave} className="space-y-3">
            <div>
              <label className="block text-xs text-gray-500 mb-1">ALM Type</label>
              <select
                value={almType}
                onChange={(e) => setAlmType(e.target.value)}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-xs focus:outline-none focus:border-blue-500"
              >
                <option value="jira">JIRA Cloud</option>
                <option value="azure_devops">Azure DevOps</option>
                <option value="linear">Linear</option>
              </select>
            </div>

            <div>
              <label className="block text-xs text-gray-500 mb-1">
                {almType === 'jira' ? 'JIRA URL' : almType === 'azure_devops' ? 'Organization URL' : 'Workspace URL'}
              </label>
              <input
                type="url"
                value={jiraUrl}
                onChange={(e) => setJiraUrl(e.target.value)}
                required
                placeholder="https://your-org.atlassian.net"
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-xs placeholder-gray-600 focus:outline-none focus:border-blue-500"
              />
            </div>

            <div>
              <label className="block text-xs text-gray-500 mb-1">Email</label>
              <input
                type="email"
                value={jiraEmail}
                onChange={(e) => setJiraEmail(e.target.value)}
                required
                placeholder="you@company.com"
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-xs placeholder-gray-600 focus:outline-none focus:border-blue-500"
              />
            </div>

            <div>
              <label className="block text-xs text-gray-500 mb-1 flex items-center gap-1">
                API Token
                <a
                  href="https://id.atlassian.com/manage-profile/security/api-tokens"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-blue-400 hover:underline"
                  onClick={(e) => e.stopPropagation()}
                >
                  <ExternalLink size={10} />
                </a>
              </label>
              <input
                type="password"
                value={apiToken}
                onChange={(e) => setApiToken(e.target.value)}
                required={!status?.configured}
                placeholder={status?.configured ? '••••••••  (leave blank to keep)' : 'Your API token'}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-xs placeholder-gray-600 focus:outline-none focus:border-blue-500"
              />
            </div>

            <div>
              <label className="block text-xs text-gray-500 mb-1">Project Key</label>
              <input
                type="text"
                value={projectKey}
                onChange={(e) => setProjectKey(e.target.value.toUpperCase())}
                required
                placeholder="MYPROJ"
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-white text-xs placeholder-gray-600 focus:outline-none focus:border-blue-500 font-mono"
              />
            </div>

            <div className="flex gap-2 pt-1">
              <button
                type="submit"
                disabled={saving}
                className="flex-1 flex items-center justify-center gap-1.5 bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-xs font-semibold py-2 rounded-lg transition-colors"
              >
                {saving ? <Loader size={12} className="animate-spin" /> : <RefreshCw size={12} />}
                {saving ? 'Connecting...' : 'Connect & Test'}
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
            After connecting, use the chat to push stories to JIRA: <br />
            <span className="italic">"Push the epics and stories to JIRA"</span>
          </p>
        </div>
      )}

      {/* Not configured prompt */}
      {!status?.configured && !expanded && (
        <button
          onClick={() => setExpanded(true)}
          className="w-full text-xs text-gray-500 hover:text-blue-400 bg-gray-900 hover:bg-gray-800 border border-dashed border-gray-700 hover:border-blue-700 rounded-xl px-3 py-2.5 transition-all"
        >
          + Connect JIRA / Azure DevOps
        </button>
      )}
    </div>
  )
}

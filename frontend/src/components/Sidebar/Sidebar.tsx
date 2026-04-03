import { useEffect, useState, useRef } from 'react'
import { useAuth } from '../../api/auth'
import { Project } from '../../api/client'
import DocumentViewer from '../DocumentViewer/DocumentViewer'
import JiraPanel from '../Integrations/JiraPanel'
import RepoPanel from '../Knowledge/RepoPanel'
import KnowledgePanel from '../Knowledge/KnowledgePanel'
import {
  FileText, GitBranch, MessageSquare, Workflow, BarChart2,
  Layers, Link, Code2, BookOpen, Download, Eye, Loader,
  Upload, Trash2, Database,
} from 'lucide-react'

interface DocSummary {
  id: number
  type: string
  title: string
  created_at: string
}

interface UploadSummary {
  id: number
  filename: string
  file_type: string
  created_at: string
}

interface Props {
  project: Project
  messageCount: number
  refreshDocs?: number
}

const CAPABILITIES = [
  { icon: MessageSquare, label: 'Requirements Elicitation', phase: 'Active' },
  { icon: FileText, label: 'BRD / FRD / PRD Generation', phase: 'Active' },
  { icon: Layers, label: 'Epic & Story Decomposition', phase: 'Active' },
  { icon: Workflow, label: 'Process Mapping', phase: 'Active' },
  { icon: BarChart2, label: 'Data Analysis', phase: 'Active' },
  { icon: Link, label: 'JIRA / ALM Integration', phase: 'Active' },
  { icon: Code2, label: 'Code Impact Analysis', phase: 'Active' },
  { icon: BookOpen, label: 'Domain Knowledge RAG', phase: 'Active' },
]

const DOC_TYPE_LABELS: Record<string, string> = {
  brd: 'BRD',
  frd: 'FRD',
  prd: 'PRD',
  user_story: 'User Stories',
  user_guide: 'User Guide',
  process_map: 'Process Map',
}

export default function Sidebar({ project, messageCount, refreshDocs }: Props) {
  const { token } = useAuth()
  const [docs, setDocs] = useState<DocSummary[]>([])
  const [loadingDocs, setLoadingDocs] = useState(false)
  const [viewingDoc, setViewingDoc] = useState<number | null>(null)
  const [uploads, setUploads] = useState<UploadSummary[]>([])
  const [uploading, setUploading] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    if (!token) return
    setLoadingDocs(true)
    fetch(`/api/documents/${project.id}`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => r.json())
      .then((data) => setDocs(Array.isArray(data) ? data : []))
      .catch(console.error)
      .finally(() => setLoadingDocs(false))
  }, [token, project.id, refreshDocs])

  useEffect(() => {
    if (!token) return
    fetch(`/api/upload/${project.id}`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => r.json())
      .then((data) => setUploads(Array.isArray(data) ? data : []))
      .catch(console.error)
  }, [token, project.id])

  async function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    if (!file || !token) return
    setUploading(true)
    const form = new FormData()
    form.append('file', file)
    try {
      const res = await fetch(`/api/upload/${project.id}`, {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` },
        body: form,
      })
      if (res.ok) {
        const data = await res.json()
        setUploads((prev) => [data, ...prev])
      }
    } catch (e) {
      console.error(e)
    } finally {
      setUploading(false)
      if (fileInputRef.current) fileInputRef.current.value = ''
    }
  }

  async function deleteUpload(id: number) {
    if (!token) return
    await fetch(`/api/upload/${project.id}/${id}`, {
      method: 'DELETE',
      headers: { Authorization: `Bearer ${token}` },
    })
    setUploads((prev) => prev.filter((u) => u.id !== id))
  }

  function downloadDoc(docId: number, format: 'pdf' | 'docx') {
    const url = `/api/documents/${project.id}/${docId}/download/${format}`
    fetch(url, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => r.blob())
      .then((blob) => {
        const a = document.createElement('a')
        a.href = URL.createObjectURL(blob)
        a.setAttribute('download', `document.${format}`)
        a.click()
      })
  }

  return (
    <div className="h-full flex flex-col p-4 bg-gray-950 text-sm overflow-y-auto">
      {/* Project stats */}
      <div className="mb-5">
        <h2 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">Project</h2>
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-4 space-y-2">
          <p className="font-semibold text-white truncate">{project.name}</p>
          {project.domain && (
            <span className="inline-block text-xs bg-blue-900/40 text-blue-300 border border-blue-800 px-2 py-0.5 rounded-full">
              {project.domain}
            </span>
          )}
          {project.description && (
            <p className="text-xs text-gray-400 line-clamp-2">{project.description}</p>
          )}
          <div className="flex gap-4 pt-1">
            <div className="text-center">
              <p className="text-lg font-bold text-white">{messageCount}</p>
              <p className="text-xs text-gray-500">Messages</p>
            </div>
            <div className="text-center">
              <p className="text-lg font-bold text-white">{docs.length}</p>
              <p className="text-xs text-gray-500">Documents</p>
            </div>
          </div>
        </div>
      </div>

      {/* Generated documents */}
      <div className="mb-5">
        <h2 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">
          Generated Documents
        </h2>
        {loadingDocs ? (
          <div className="flex justify-center py-4">
            <Loader size={16} className="text-blue-400 animate-spin" />
          </div>
        ) : docs.length === 0 ? (
          <p className="text-xs text-gray-600 italic px-1">
            Documents generated in chat will appear here.
          </p>
        ) : (
          <div className="space-y-2">
            {docs.map((doc) => (
              <div key={doc.id} className="bg-gray-900 border border-gray-800 rounded-xl p-3">
                <div className="flex items-start gap-2">
                  <FileText size={14} className="text-blue-400 mt-0.5 shrink-0" />
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-medium text-white truncate">{doc.title}</p>
                    <span className="inline-block mt-0.5 text-xs bg-gray-800 text-gray-400 px-1.5 py-0.5 rounded">
                      {DOC_TYPE_LABELS[doc.type] ?? doc.type.toUpperCase()}
                    </span>
                  </div>
                </div>
                <div className="flex gap-2 mt-2">
                  <button
                    onClick={() => setViewingDoc(doc.id)}
                    className="flex items-center gap-1 text-xs text-gray-400 hover:text-blue-400 transition-colors"
                  >
                    <Eye size={12} /> View
                  </button>
                  <button
                    onClick={() => downloadDoc(doc.id, 'pdf')}
                    className="flex items-center gap-1 text-xs text-gray-400 hover:text-blue-400 transition-colors"
                  >
                    <Download size={12} /> PDF
                  </button>
                  <button
                    onClick={() => downloadDoc(doc.id, 'docx')}
                    className="flex items-center gap-1 text-xs text-gray-400 hover:text-blue-400 transition-colors"
                  >
                    <Download size={12} /> DOCX
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* File uploads */}
      <div className="mb-5">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-xs font-semibold text-gray-500 uppercase tracking-wider">
            Uploaded Files
          </h2>
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="flex items-center gap-1 text-xs text-blue-400 hover:text-blue-300 disabled:opacity-40 transition-colors"
          >
            {uploading ? <Loader size={12} className="animate-spin" /> : <Upload size={12} />}
            {uploading ? 'Uploading...' : 'Upload'}
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.xlsx,.xls,.pdf,.docx,.txt"
            className="hidden"
            onChange={handleFileUpload}
          />
        </div>

        {uploads.length === 0 ? (
          <p className="text-xs text-gray-600 italic px-1">
            Upload CSV/Excel for data analysis, or PDFs for domain knowledge.
          </p>
        ) : (
          <div className="space-y-1.5">
            {uploads.map((u) => (
              <div key={u.id} className="flex items-center gap-2 px-3 py-2 bg-gray-900 border border-gray-800 rounded-lg group">
                <Database size={12} className={u.file_type === 'data' ? 'text-green-400' : 'text-gray-500'} />
                <span className="flex-1 text-xs text-gray-300 truncate">{u.filename}</span>
                <button
                  onClick={() => deleteUpload(u.id)}
                  className="opacity-0 group-hover:opacity-100 text-gray-600 hover:text-red-400 transition-all"
                >
                  <Trash2 size={11} />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* JIRA Integration */}
      <JiraPanel projectId={project.id} />

      {/* Domain Knowledge RAG */}
      <KnowledgePanel projectId={project.id} refreshTrigger={refreshDocs} />

      {/* Code Repository */}
      <RepoPanel projectId={project.id} />

      {/* Agent capabilities */}
      <div className="mb-5">
        <h2 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">
          Agent Capabilities
        </h2>
        <div className="space-y-1.5">
          {CAPABILITIES.map(({ icon: Icon, label, phase }) => (
            <div key={label} className="flex items-center gap-3 px-3 py-2 rounded-lg bg-gray-900 border border-gray-800">
              <Icon size={14} className={phase === 'Active' ? 'text-blue-400' : 'text-gray-600'} />
              <span className={`flex-1 text-xs ${phase === 'Active' ? 'text-gray-200' : 'text-gray-500'}`}>
                {label}
              </span>
              <span className={`text-xs px-1.5 py-0.5 rounded-full ${
                phase === 'Active'
                  ? 'bg-green-900/40 text-green-400 border border-green-800'
                  : 'bg-gray-800 text-gray-600 border border-gray-700'
              }`}>
                {phase}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Quick tips */}
      <div className="mb-5">
        <h2 className="text-xs font-semibold text-gray-500 uppercase tracking-wider mb-3">Quick Tips</h2>
        <div className="space-y-2 text-xs text-gray-500">
          <p>• "Generate a BRD for this project"</p>
          <p>• "Create user stories for [feature]"</p>
          <p>• "Decompose [feature] into epics and stories"</p>
          <p>• "Elicit requirements for [system]"</p>
          <p>• "Map the customer onboarding process as a swimlane diagram"</p>
          <p>• "Draw a sequence diagram for the payment flow"</p>
          <p>• "Analyze the uploaded data and show me key insights"</p>
          <p>• "Create a chart of sales trends from the uploaded CSV"</p>
        </div>
      </div>

      <div className="mt-auto pt-4 border-t border-gray-800">
        <div className="flex items-center gap-2 text-xs text-gray-600">
          <GitBranch size={12} />
          <span>Phase 6 — Production Ready</span>
        </div>
      </div>

      {/* Document viewer modal */}
      {viewingDoc !== null && (
        <DocumentViewer
          projectId={project.id}
          docId={viewingDoc}
          onClose={() => setViewingDoc(null)}
        />
      )}
    </div>
  )
}

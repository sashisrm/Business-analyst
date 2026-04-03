import { useState, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { useAuth } from '../../api/auth'
import { FileText, Download, X, Loader } from 'lucide-react'

interface Props {
  projectId: number
  docId: number
  onClose: () => void
}

interface DocDetail {
  id: number
  type: string
  title: string
  content: string
  created_at: string
}

export default function DocumentViewer({ projectId, docId, onClose }: Props) {
  const { token } = useAuth()
  const [doc, setDoc] = useState<DocDetail | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetch(`/api/documents/${projectId}/${docId}`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then((r) => r.json())
      .then(setDoc)
      .finally(() => setLoading(false))
  }, [projectId, docId, token])

  function download(format: 'pdf' | 'docx') {
    const url = `/api/documents/${projectId}/${docId}/download/${format}`
    const a = document.createElement('a')
    a.href = url
    a.setAttribute('download', '')
    // Add auth header via fetch + blob
    fetch(url, { headers: { Authorization: `Bearer ${token}` } })
      .then((r) => r.blob())
      .then((blob) => {
        const blobUrl = URL.createObjectURL(blob)
        a.href = blobUrl
        a.click()
        URL.revokeObjectURL(blobUrl)
      })
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm p-4">
      <div className="bg-gray-900 border border-gray-700 rounded-2xl w-full max-w-4xl max-h-[90vh] flex flex-col shadow-2xl">
        {/* Header */}
        <div className="flex items-center gap-3 px-5 py-4 border-b border-gray-800">
          <FileText size={20} className="text-blue-400 shrink-0" />
          <h2 className="flex-1 font-semibold text-white truncate">{doc?.title ?? 'Loading...'}</h2>
          <div className="flex items-center gap-2">
            <button
              onClick={() => download('docx')}
              disabled={!doc}
              className="flex items-center gap-1.5 text-xs bg-gray-800 hover:bg-gray-700 disabled:opacity-40 text-gray-300 px-3 py-1.5 rounded-lg transition-colors"
            >
              <Download size={13} />
              DOCX
            </button>
            <button
              onClick={() => download('pdf')}
              disabled={!doc}
              className="flex items-center gap-1.5 text-xs bg-blue-700 hover:bg-blue-600 disabled:opacity-40 text-white px-3 py-1.5 rounded-lg transition-colors"
            >
              <Download size={13} />
              PDF
            </button>
            <button
              onClick={onClose}
              className="p-1.5 text-gray-400 hover:text-white rounded-lg hover:bg-gray-800 transition-colors"
            >
              <X size={18} />
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto px-8 py-6">
          {loading ? (
            <div className="flex items-center justify-center py-20">
              <Loader size={24} className="text-blue-400 animate-spin" />
            </div>
          ) : doc ? (
            <div className="prose-ba max-w-none">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{doc.content}</ReactMarkdown>
            </div>
          ) : (
            <p className="text-gray-400 text-center py-10">Failed to load document.</p>
          )}
        </div>
      </div>
    </div>
  )
}

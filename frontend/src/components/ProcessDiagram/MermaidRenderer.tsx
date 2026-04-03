import { useEffect, useRef, useState } from 'react'
import mermaid from 'mermaid'
import { ZoomIn, ZoomOut, Download } from 'lucide-react'

mermaid.initialize({
  startOnLoad: false,
  theme: 'dark',
  themeVariables: {
    background: '#111827',
    primaryColor: '#1d4ed8',
    primaryTextColor: '#f9fafb',
    primaryBorderColor: '#374151',
    lineColor: '#6b7280',
    secondaryColor: '#1f2937',
    tertiaryColor: '#111827',
  },
  flowchart: { curve: 'basis', padding: 20 },
  securityLevel: 'loose',
})

// Recognised Mermaid diagram type keywords
const DIAGRAM_TYPES = [
  'flowchart', 'graph', 'sequenceDiagram', 'classDiagram', 'stateDiagram',
  'stateDiagram-v2', 'erDiagram', 'journey', 'gantt', 'pie', 'gitGraph',
  'mindmap', 'timeline', 'quadrantChart', 'xychart-beta', 'block-beta',
]

function cleanCode(raw: string): string {
  let code = raw.trim()
  // Strip stray "mermaid" keyword some LLMs emit as the first line
  if (/^mermaid\s*\n/i.test(code)) {
    code = code.replace(/^mermaid\s*\n/i, '').trim()
  }
  // Collapse excess blank lines
  return code.replace(/\n{3,}/g, '\n\n')
}

/** Returns true only when the code starts with a recognised diagram type — i.e. it is not partial/mid-stream */
function isComplete(code: string): boolean {
  const first = code.split('\n')[0].trim().toLowerCase()
  return DIAGRAM_TYPES.some((t) => first.startsWith(t.toLowerCase()))
}

interface Props {
  code: string
}

export default function MermaidRenderer({ code }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const [svg, setSvg] = useState<string>('')
  const [error, setError] = useState<string>('')
  const [zoom, setZoom] = useState(1)

  useEffect(() => {
    const cleaned = cleanCode(code)
    if (!cleaned || !isComplete(cleaned)) return // ignore partial/empty code mid-stream

    setError('')

    // Debounce: wait 450ms after the code stops changing before attempting render.
    // During SSE streaming each chunk triggers this effect; the timer keeps resetting
    // so Mermaid only renders once the full diagram has arrived.
    const timer = setTimeout(async () => {
      const renderId = `mermaid-${Date.now()}-${Math.random().toString(36).slice(2)}`
      try {
        const { svg: rendered } = await mermaid.render(renderId, cleaned)
        const responsive = rendered
          .replace(/width="[^"]*"/, 'width="100%"')
          .replace(/height="[^"]*"/, 'height="auto"')
        setSvg(responsive)
      } catch (err: unknown) {
        const msg = err instanceof Error ? err.message : String(err)
        // Strip the noisy "mermaid version X.X.X" suffix v11 appends to every error
        setError(msg.replace(/\s*mermaid version[\s\d.]+$/i, '').trim())
      }
    }, 450)

    return () => clearTimeout(timer)
  }, [code])

  function downloadSvg() {
    const blob = new Blob([svg], { type: 'image/svg+xml' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'diagram.svg'
    a.click()
    URL.revokeObjectURL(url)
  }

  // Still streaming or not yet valid — show nothing (no flash of error)
  const cleaned = cleanCode(code)
  if (!svg && !error && (!cleaned || !isComplete(cleaned))) {
    return null
  }

  if (error) {
    return (
      <div className="my-3 rounded-xl border border-red-800 bg-red-900/20 overflow-hidden">
        <div className="px-3 py-2 border-b border-red-900">
          <span className="text-xs font-medium text-red-400">Diagram syntax error</span>
        </div>
        <pre className="p-3 text-xs text-red-300 whitespace-pre-wrap font-mono">{error}</pre>
        <details className="border-t border-red-900">
          <summary className="px-3 py-1.5 text-xs text-gray-500 cursor-pointer hover:text-gray-400">
            Show raw code
          </summary>
          <pre className="p-3 text-xs text-gray-400 whitespace-pre-wrap font-mono bg-gray-950">{cleaned}</pre>
        </details>
      </div>
    )
  }

  if (!svg) {
    return (
      <div className="my-3 p-4 bg-gray-800 rounded-lg text-gray-500 text-sm animate-pulse">
        Rendering diagram…
      </div>
    )
  }

  return (
    <div className="my-4 bg-gray-900 border border-gray-700 rounded-xl overflow-hidden">
      <div className="flex items-center justify-between px-3 py-2 border-b border-gray-800 bg-gray-950">
        <span className="text-xs text-gray-500 font-medium">Process Diagram</span>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setZoom((z) => Math.max(0.4, z - 0.2))}
            className="p-1 text-gray-500 hover:text-white rounded transition-colors"
            title="Zoom out"
          >
            <ZoomOut size={14} />
          </button>
          <span className="text-xs text-gray-500 w-10 text-center">{Math.round(zoom * 100)}%</span>
          <button
            onClick={() => setZoom((z) => Math.min(2.5, z + 0.2))}
            className="p-1 text-gray-500 hover:text-white rounded transition-colors"
            title="Zoom in"
          >
            <ZoomIn size={14} />
          </button>
          <button
            onClick={downloadSvg}
            className="p-1 text-gray-500 hover:text-white rounded transition-colors"
            title="Download SVG"
          >
            <Download size={14} />
          </button>
        </div>
      </div>
      <div className="overflow-auto p-4" style={{ maxHeight: '520px' }}>
        <div
          ref={containerRef}
          style={{ transform: `scale(${zoom})`, transformOrigin: 'top center', transition: 'transform 0.15s' }}
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      </div>
    </div>
  )
}

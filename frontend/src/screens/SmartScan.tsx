import { ArrowRight, FileText, FolderOpen, ScanLine, ShieldCheck, Trash2 } from 'lucide-react'
import { motion } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import { release, request, type Finding, type Goal, type Intent, type Recommendation, type Risk, type Scan } from '../bridge'
import { ActionIcon, Editor, EmptyState, PageTitle, Panel } from '../components/workspace'
import { Button, SelectBox, ToggleGroup } from '../components/ui'
import { useTask, type PageProps } from '../task'

export type Transfer = { text: string; algorithm: Recommendation['algorithm']; intent: Intent; risk: Risk }
const intents: { value: Intent; label: string }[] = [
  { value: 'store', label: 'Store' }, { value: 'send', label: 'Send' }, { value: 'verify', label: 'Verify' },
]
const goals: { value: Goal; label: string }[] = [
  { value: 'accidental', label: 'Accidental change' }, { value: 'tampering', label: 'Tampering' }, { value: 'author', label: 'Prove authorship' },
]
const names: Record<Recommendation['algorithm'], string> = {
  'aes-256-gcm': 'AES-256-GCM', 'rsa-hybrid': 'Hybrid RSA', 'sha-256': 'SHA-256',
  'hmac-sha256': 'HMAC-SHA256', 'rsa-pss': 'RSA-PSS signature', none: 'Encryption optional',
}
const severityOrder: Risk[] = ['high', 'medium', 'low']
// Keep the excerpt readable even when the full document and findings list are large.
const excerptChars = 360

function HighlightedExcerpt({ text, findings, selected }: { text: string; findings: Finding[]; selected: Finding }) {
  const start = Math.max(0, selected.start - Math.floor(excerptChars / 3))
  const end = Math.min(text.length, start + excerptChars)
  const overlap = findings.filter((item) => item.start < end && item.end > start)
  const bounds = [...new Set([start, end, ...overlap.flatMap((item) => [Math.max(start, item.start), Math.min(end, item.end)])])]
    .sort((a, b) => a - b)
  return <pre className="highlight-preview" aria-label="Highlighted excerpt">
    {start > 0 && '…'}
    {bounds.slice(0, -1).map((point, index) => {
      const next = bounds[index + 1]
      const severity = severityOrder.find((level) => overlap.some((item) => item.severity === level && item.start <= point && item.end >= next))
      const slice = text.slice(point, next)
      return severity ? <mark key={point} data-risk={severity}>{slice}</mark> : <span key={point}>{slice}</span>
    })}
    {end < text.length && '…'}
  </pre>
}

export function SmartScan({ ready, report, apply }: PageProps & { apply: (transfer: Transfer) => void }) {
  const [text, setText] = useState('')
  const [scan, setScan] = useState<Scan | null>(null)
  const [selected, setSelected] = useState(0)
  const [intent, setIntent] = useState<Intent>('store')
  const [goal, setGoal] = useState<Goal>('accidental')
  const [recommendation, setRecommendation] = useState<Recommendation | null>(null)
  const editor = useRef<HTMLTextAreaElement>(null)
  const task = useTask(report)

  useEffect(() => {
    if (!scan) return
    let current = true
    void request('recommend', { token: scan.token, intent, goal: intent === 'verify' ? goal : null }).then((result) => {
      if (!current) return
      setRecommendation(result.data)
      if (result.status === 'error') report(result)
    })
    return () => { current = false }
  }, [goal, intent, report, scan])

  function resetScan() {
    release(scan?.token)
    setScan(null)
    setSelected(0)
    setRecommendation(null)
  }

  function changeText(value: string) {
    task.invalidate()
    resetScan()
    setText(value)
  }

  function analyze() {
    resetScan()
    void task.run(() => request('scan', { text }), 'Analyzing your text…', (result) => setScan(result.data), (data) => release(data.token))
  }

  function load() {
    void task.run(() => request('loadText', { kind: 'text' }), 'Loading text…', (result) => {
      if (result.data !== null) changeText(result.data)
    })
  }

  function applyRecommendation(alternate = false) {
    if (!scan || !recommendation) return
    apply({ text, algorithm: alternate ? 'aes-256-gcm' : recommendation.algorithm, intent, risk: scan.report.level })
  }

  const risks = scan?.report
  const finding = risks?.findings[selected]

  return <>
    <PageTitle title="Smart Scan" description="Find sensitive details and choose how to protect your text." />
    <div className="workspace-grid scan-grid">
      <Panel title="Text to scan" icon={FileText} className="scan-input-panel" tools={<Button size="compact" variant="quiet" onClick={load} disabled={!ready || task.busy}>
        <FolderOpen size={15} /> Load text
      </Button>}>
        <Editor ref={editor} label="Text to scan" className="scan-editor" placeholder="Paste a message or open a local text file…"
          value={text} onChange={(event) => changeText(event.target.value)} disabled={task.busy} />
        <div className="toolbar editor-footer">
          <Button variant="primary" onClick={analyze} disabled={!ready || task.busy}><ActionIcon icon={ScanLine} busy={task.busy} /> Analyze text</Button>
          <Button size="compact" variant="quiet" onClick={() => { changeText(''); report({ status: 'ok', message: 'Scan cleared.' }) }}>
            <Trash2 size={15} /> Clear
          </Button>
        </div>
      </Panel>
      <div className="panel-stack">
        <Panel title="Findings" icon={ScanLine} className="scan-findings" tools={risks && <span className="risk-badge" data-risk={risks.level}>{risks.level} risk</span>}>
          {risks ? <>
            <ul className="findings">
              {risks.findings.map((item, index) => <li key={`${item.kind}-${item.start}-${item.end}`}>
                <button type="button" aria-pressed={index === selected} onClick={() => {
                  setSelected(index)
                  editor.current?.setSelectionRange(item.start, item.end)
                }}><span className="finding-dot" data-risk={item.severity} /><span>{item.message}</span><small>{item.severity}</small></button>
              </li>)}
              {risks.findings.length === 0 && <li className="muted">{risks.reasons.join(' ')}</li>}
            </ul>
            {finding && <HighlightedExcerpt text={text} findings={risks.findings} selected={finding} />}
            {risks.ml_level && <details className="confidence"><summary>Classifier probabilities</summary>
              <div className="confidence-grid">{severityOrder.map((risk) => {
                const probability = risks.ml_probabilities[risk] ?? 0
                return <div key={risk} data-risk={risk}><span>{risk}</span><span>{Math.round(probability * 100)}%</span>
                  <span className="confidence-bar"><motion.span initial={{ width: 0 }} animate={{ width: `${probability * 100}%` }} /></span></div>
              })}</div>
              {risks.findings.length > 0 && <p>{risks.reasons.join(' · ')}</p>}
            </details>}
          </> : <EmptyState icon={ScanLine} title={task.busy ? 'Working…' : 'Ready to scan'} busy={task.busy}>
            {task.busy ? 'Waiting for the local engine.' : 'Analyze your text to see highlighted findings and a risk level.'}
          </EmptyState>}
        </Panel>
        <Panel title="Recommendation" icon={ShieldCheck} className="recommendation-panel">
          <div className="toolbar intent-controls">
            <ToggleGroup label="What do you want to do?" value={intent} choices={intents} change={(next) => {
              if (next !== intent) { setRecommendation(null); setIntent(next) }
            }} />
            {intent === 'verify' && <SelectBox label="Verification goal" choices={goals} value={goal} change={(next) => {
              if (next !== goal) { setRecommendation(null); setGoal(next) }
            }} />}
          </div>
          {recommendation ? <motion.div className="recommendation" key={recommendation.algorithm} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }}>
            <strong>{names[recommendation.algorithm]}</strong>
            <p>{recommendation.rationale}</p>
            {recommendation.warnings.map((warning) => <p key={warning} className="warning-copy">{warning}</p>)}
            <div className="action-row">
              {recommendation.algorithm !== 'none' && <Button variant="primary" onClick={() => applyRecommendation()}>
                Open {recommendation.tab} <ArrowRight size={15} />
              </Button>}
              {recommendation.algorithm === 'rsa-hybrid' && <Button onClick={() => applyRecommendation(true)}>Use AES instead</Button>}
            </div>
          </motion.div> : <p className="muted recommendation-placeholder">{scan ? 'Choosing a recommendation…' : 'Choose an intent, then analyze your text for a recommendation.'}</p>}
        </Panel>
      </div>
    </div>
  </>
}

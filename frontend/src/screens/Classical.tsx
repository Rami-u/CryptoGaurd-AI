import { ArrowRight, Binary, FileText, FolderOpen, ScanSearch, Trash2, TriangleAlert } from 'lucide-react'
import { motion } from 'motion/react'
import { useEffect, useRef, useState } from 'react'
import { request, type Candidate, type ClassicalAlgorithm, type ClassicalTrace, type LetterStep } from '../bridge'
import { PlaybackControls, usePlayback } from '../components/playback'
import { Button, SelectBox, ToggleGroup } from '../components/ui'
import { ActionIcon, Editor, EmptyState, OutputPanel, PageTitle, Panel } from '../components/workspace'
import { useTask, type PageProps } from '../task'

const livePreviewLimit = 4096
const previewWait = 180
const visibleSteps = 18
const algorithms = [{ value: 'Caesar', label: 'Caesar' }, { value: 'Vigenere', label: 'Vigenère' }] as const
const directions = [{ value: 'encrypt', label: 'Encrypt' }, { value: 'decrypt', label: 'Decrypt' }] as const

function visibleLetter(letter: string): string {
  if (letter === ' ') return '␠'
  if (letter === '\n') return '↵'
  if (letter === '\t') return '⇥'
  return letter
}

function Alphabet({ trace, step }: { trace: ClassicalTrace; step?: LetterStep }) {
  const column = step?.shift != null ? trace.alphabet.indexOf(step.source.toUpperCase()) : -1
  return <div className="alphabet" aria-label="Caesar alphabet mapping">
    {[trace.alphabet, trace.rows[0]].map((row, index) => <div className="alphabet-row" key={index}>
      <span>{index === 0 ? 'From' : 'To'}</span>
      {[...row].map((letter, i) => <span className="matrix-cell" key={`${letter}-${i}`} data-current={i === column}>{letter}</span>)}
    </div>)}
  </div>
}

function Matrix({ trace, step, decrypt }: { trace: ClassicalTrace; step?: LetterStep; decrypt: boolean }) {
  const canvas = useRef<HTMLDivElement>(null)
  const selected = useRef<HTMLTableCellElement>(null)
  const row = step?.key_letter
  const column = step?.shift != null ? trace.alphabet.indexOf((decrypt ? step.target : step.source).toUpperCase()) : -1
  useEffect(() => {
    const viewport = canvas.current
    const cell = selected.current
    if (!viewport || !cell) return
    const bounds = viewport.getBoundingClientRect()
    const focus = cell.getBoundingClientRect()
    if (focus.top < bounds.top + cell.offsetHeight || focus.bottom > bounds.bottom) {
      viewport.scrollTop += focus.top - bounds.top - viewport.clientHeight / 2
    }
    if (focus.left < bounds.left + cell.offsetWidth || focus.right > bounds.right) {
      viewport.scrollLeft += focus.left - bounds.left - viewport.clientWidth / 2
    }
  }, [column, row])

  return <div ref={canvas} className="matrix-scroll" tabIndex={0} aria-label="Vigenère square, scroll to read all rows">
    <table className="matrix" aria-label="Vigenère square">
      <thead><tr><th scope="col">Key</th>{[...trace.alphabet].map((letter, index) => <th scope="col" key={letter} data-current={index === column}>{letter}</th>)}</tr></thead>
      <tbody>{trace.rows.map((letters, index) => {
        const header = trace.alphabet[index]
        return <tr key={header}><th scope="row" data-current={header === row}>{header}</th>{[...letters].map((letter, item) => {
          const current = header === row && item === column
          return <td key={item} ref={current ? selected : undefined} data-current={current}
            data-axis={header === row || item === column}>{letter}</td>
        })}</tr>
      })}</tbody>
    </table>
  </div>
}

function TracePlayer({ trace, algorithm, decrypt, active }: { trace: ClassicalTrace; algorithm: ClassicalAlgorithm; decrypt: boolean; active: boolean }) {
  const player = usePlayback(trace.steps.length, active)
  const { cursor, reset } = player
  const step = cursor > 0 ? trace.steps[cursor - 1] : undefined
  const start = Math.max(0, cursor - visibleSteps)
  const visible = trace.steps.slice(start, start + visibleSteps)
  useEffect(reset, [reset, trace])

  return <>
    <div className="trace-lead">
        <motion.div key={cursor} className="character-transform" initial={{ opacity: 0, y: 5 }} animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.11 }}>
          <span>{step ? visibleLetter(step.source) : '·'}</span><ArrowRight size={20} /><span>{step ? visibleLetter(step.target) : '·'}</span>
        </motion.div>
      <span>{!step ? 'Play or step through the transformation.' : step.shift === null ? 'Copied as typed' :
        `${step.key_letter ? `Key ${step.key_letter} · ` : ''}Shift ${step.shift > 0 ? '+' : ''}${step.shift}`}</span>
    </div>
    <div className="character-strip" aria-label="Transformation steps">
      {visible.map((item, index) => <button key={start + index} type="button" data-current={cursor === start + index + 1}
        aria-label={`Step ${start + index + 1}`} onClick={() => player.seek(start + index + 1)}>
        <span>{visibleLetter(item.source)}</span><span>{cursor > start + index ? visibleLetter(item.target) : '·'}</span>
      </button>)}
    </div>
    {algorithm === 'Caesar' ? <Alphabet trace={trace} step={step} /> : <Matrix trace={trace} step={step} decrypt={decrypt} />}
    <PlaybackControls player={player} />
    {trace.character_count > trace.steps.length && <p className="muted">Playback shows the first {trace.steps.length} characters. Output contains the complete result.</p>}
  </>
}

export function Classical({ ready, limits, report, active }: PageProps & { active: boolean }) {
  const [algorithm, setAlgorithm] = useState<ClassicalAlgorithm>('Caesar')
  const [direction, setDirection] = useState<'encrypt' | 'decrypt'>('encrypt')
  const [text, setText] = useState('')
  const [key, setKey] = useState('')
  const [trace, setTrace] = useState<ClassicalTrace | null>(null)
  const [candidates, setCandidates] = useState<Candidate[] | null>(null)
  const [candidateIndex, setCandidateIndex] = useState(0)
  const skipPreview = useRef(false)
  const task = useTask(report)
  const decrypt = direction === 'decrypt'
  const fromCaesar = algorithm === 'Caesar'

  useEffect(() => {
    if (!ready || !active || !text || !key || text.length > livePreviewLimit || candidates || skipPreview.current) return
    let current = true
    const timer = window.setTimeout(() => {
      void request('traceClassical', { text, key, algorithm, decrypt }).then((result) => {
        if (current) setTrace(result.data)
      })
    }, previewWait)
    return () => { current = false; window.clearTimeout(timer) }
  }, [active, algorithm, candidates, decrypt, key, ready, text])

  function changed() {
    skipPreview.current = false
    task.invalidate()
    setTrace(null)
    setCandidates(null)
  }

  function transform() {
    skipPreview.current = true
    setCandidates(null)
    setTrace(null)
    void task.run(() => request('traceClassical', { text, key, algorithm, decrypt }), 'Transforming text…', (result) => setTrace(result.data))
  }

  function rank() {
    setTrace(null)
    void task.run(() => request('breakCaesar', { text }), 'Ranking Caesar shifts…', (result) => {
      setCandidates(result.data)
      setCandidateIndex(0)
    })
  }

  const result = candidates?.[candidateIndex]?.[1] ?? trace?.output ?? null
  const maxScore = candidates?.[0]?.[2] || 1

  return <>
    <PageTitle title="Classical ciphers" description="Watch Caesar shifts and Vigenère key letters transform a message." />
    <div className="workspace-grid classical-grid">
      <Panel title="Message" icon={FileText} tools={<Button size="compact" variant="quiet" disabled={!ready || task.busy} onClick={() => {
        void task.run(() => request('loadText', { kind: 'text' }), 'Loading text…', (load) => {
          if (load.data !== null) { changed(); setText(load.data) }
        })
      }}><FolderOpen size={15} /> Load text</Button>}>
        <div className="field-stack">
          <div className="toolbar">
            <SelectBox label="Classical cipher" value={algorithm} choices={[...algorithms]} disabled={task.busy} change={(next) => {
              if (next !== algorithm) { changed(); setAlgorithm(next); setKey('') }
            }} />
            <ToggleGroup label="Cipher direction" value={direction} choices={[...directions]} disabled={task.busy} change={(next) => {
              if (next !== direction) { changed(); setDirection(next) }
            }} />
          </div>
          <Editor label="Classical input" placeholder="Enter a message to see the cipher in action…" value={text} disabled={task.busy}
            onChange={(event) => { changed(); setText(event.target.value) }} />
          <label className="field"><span>{fromCaesar ? 'Shift' : 'Vigenère key'}</span><input className="input" value={key}
            placeholder={fromCaesar ? `1–${limits?.caesar_shift ?? '…'}` : 'Letters A–Z'} disabled={task.busy} spellCheck={false}
            onChange={(event) => { changed(); setKey(event.target.value) }} /></label>
          {fromCaesar && limits && <input type="range" aria-label="Caesar shift" min={1} max={limits.caesar_shift}
            value={Number(key) || 1} disabled={task.busy} onChange={(event) => { changed(); setKey(event.target.value) }} />}
          <div className="action-row">
            <Button variant="primary" onClick={transform} disabled={!ready || task.busy}><ActionIcon icon={ArrowRight} busy={task.busy} />{decrypt ? 'Decrypt' : 'Encrypt'}</Button>
            {fromCaesar && <Button onClick={rank} disabled={!ready || task.busy}><ScanSearch size={15} /> Break it</Button>}
            <Button variant="quiet" onClick={() => { changed(); setText(''); setKey(''); report({ status: 'ok', message: 'Classical inputs cleared.' }) }}>
              <Trash2 size={15} /> Clear
            </Button>
          </div>
          <p className="inline-warning"><TriangleAlert size={15} /> Educational only. These ciphers are insecure.</p>
        </div>
      </Panel>
      <div className="panel-stack">
        <Panel title={candidates ? 'Ranked shifts' : 'Cipher playback'} icon={Binary} className="visual-panel">
          {candidates ? <>
            <p className="muted">Select a candidate to inspect its decoded text. The score measures resemblance to English.</p>
            <ol className="rank-list">
              {candidates.map(([shift, , score], index) => <li key={shift}><button type="button" aria-pressed={candidateIndex === index}
                onClick={() => setCandidateIndex(index)}>
                <span>Shift {shift}</span><span className="rank-track"><motion.span initial={{ width: 0 }} animate={{ width: `${score / maxScore * 100}%` }} /></span>
                <span>{score.toFixed(4)}</span>
              </button></li>)}
            </ol>
          </> : trace ? <TracePlayer trace={trace} algorithm={algorithm} decrypt={decrypt} active={active} /> :
            <EmptyState icon={Binary} title="See the letters move">Enter a message and key to reveal the alphabet mapping. Run the cipher to replay longer inputs.</EmptyState>}
        </Panel>
        <OutputPanel text={result} task={task} />
      </div>
    </div>
  </>
}

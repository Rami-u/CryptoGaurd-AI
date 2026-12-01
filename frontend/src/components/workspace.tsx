import {
  ArrowDownToLine, ArrowUpFromLine, CheckCircle2, Clipboard, File, FolderOpen, LoaderCircle,
  ShieldCheck, TriangleAlert, XCircle, type LucideIcon,
} from 'lucide-react'
import { motion } from 'motion/react'
import { useId, useState, type ComponentProps, type ReactNode } from 'react'
import {
  copyText, release, request, type Feedback, type FileOutput, type FileScope, type FileSelection,
  type PackageDetails, type TextKind,
} from '../bridge'
import type { Task } from '../task'
import { Button, ToggleGroup, cn } from './ui'

const headingMotion = { active: { opacity: 1, y: 0 }, inactive: { opacity: 0, y: 6 } }
const headingGroup = { active: { transition: { staggerChildren: 0.045 } } }

export function PageTitle({ title, description, tools }: { title: string; description: string; tools?: ReactNode }) {
  return <header className="page-title">
    <motion.div variants={headingGroup}>
      <motion.h1 variants={headingMotion}>{title}</motion.h1>
      <motion.p variants={headingMotion}>{description}</motion.p>
    </motion.div>
    {tools}
  </header>
}

export function Panel({ title, icon: Icon, tools, children, className, reveal }: {
  title: string; icon?: LucideIcon; tools?: ReactNode; children: ReactNode; className?: string; reveal?: boolean
}) {
  return (
    <motion.section className={cn('panel', className)} initial={reveal ? { opacity: 0.72, y: 8 } : false}
      whileInView={reveal ? { opacity: 1, y: 0 } : undefined} viewport={{ once: true, amount: 0.12 }}>
      <div className="panel-header">
        <h2>{Icon && <Icon size={17} aria-hidden="true" />}{title}</h2>
        {tools && <div className="action-row">{tools}</div>}
      </div>
      {children}
    </motion.section>
  )
}

export function EmptyState({ icon: Icon = ShieldCheck, title, children, busy = false }: {
  icon?: LucideIcon; title: string; children: ReactNode; busy?: boolean
}) {
  return <div className="empty-state" data-busy={busy}>
    <div className="empty-art" aria-hidden="true"><div className="empty-icon">
      {busy ? <LoaderCircle size={25} className="spinner" /> : <Icon size={25} />}
    </div></div>
    <h3>{title}</h3><p>{children}</p>
  </div>
}

export function Editor({ label, className, ...props }: ComponentProps<'textarea'> & { label: string }) {
  return <textarea className={cn('editor', className)} aria-label={label} spellCheck={false} autoCapitalize="off"
    autoComplete="off" autoCorrect="off" {...props} />
}

export function ActionIcon({ busy, icon: Icon }: { busy: boolean; icon: LucideIcon }) {
  return busy ? <LoaderCircle size={16} className="spinner" aria-hidden="true" /> : <Icon size={16} aria-hidden="true" />
}

export type Payload = { mode: 'text' | 'file'; text: string; file: FileSelection | null }
export const emptyPayload: Payload = { mode: 'text', text: '', file: null }

export function payloadFields(payload: Payload): { text: string; file: string | null } {
  return payload.mode === 'file' ? { text: '', file: payload.file?.token ?? null } : { text: payload.text, file: null }
}

const payloadChoices = [{ value: 'text', label: 'Text' }, { value: 'file', label: 'File' }] as const

export function PayloadEditor({ value, change, task, scope, ready, encrypted, label }: {
  value: Payload; change: (next: Payload) => void; task: Task; scope: FileScope; ready: boolean;
  encrypted?: boolean; label: string
}) {
  const disabled = !ready || task.busy

  function pick() {
    void task.run(() => request('chooseFile', { scope, encrypted: Boolean(encrypted) }), 'Choosing a file…', (result) => {
      if (result.data) change({ ...value, file: result.data, mode: 'file' })
    }, (file) => release(file.token))
  }

  function loadText() {
    void task.run(() => request('loadText', { kind: encrypted ? 'package' : 'text' }), 'Loading text…', (result) => {
      if (result.data !== null) {
        change({ ...emptyPayload, text: result.data })
      }
    })
  }

  return (
    <div className="field-stack">
      <div className="toolbar">
        <ToggleGroup label="Input type" choices={[...payloadChoices]} value={value.mode}
          change={(mode) => change({ ...value, mode })} disabled={task.busy} />
        {value.mode === 'text' && <Button size="compact" variant="quiet" disabled={disabled} onClick={loadText}>
          <FolderOpen size={15} /> Load text
        </Button>}
      </div>
      {value.mode === 'text' ? (
        <Editor label={label} value={value.text} disabled={task.busy} placeholder={encrypted ? 'Paste the Base64 package…' : 'Enter or paste text…'}
          onChange={(event) => change({ ...value, text: event.target.value })} />
      ) : (
        <div className="file-picker">
          <File size={26} />
          <div><strong title={value.file?.name}>{value.file?.name ?? 'Choose a local file'}</strong><span>Open a file to process it in Python.</span></div>
          <Button size="compact" onClick={pick} disabled={disabled}><FolderOpen size={15} /> Browse</Button>
        </div>
      )}
    </div>
  )
}

export function OutputPanel({ text, file, kind = 'text', task, note, reuse }: {
  text: string | null; file?: FileOutput | null; kind?: TextKind; task: Task; note?: string; reuse?: () => void
}) {
  const hasOutput = text !== null || Boolean(file)

  function copy() {
    if (text !== null) void task.run(() => copyText(text), 'Copying…')
  }

  function save() {
    if (file) void task.run(() => request('saveFile', { token: file.token }), 'Saving output…')
    else if (text !== null) void task.run(() => request('saveText', { text, kind }), 'Saving output…')
  }

  return (
    <Panel title="Output" icon={ArrowUpFromLine} tools={<>
      <Button size="compact" variant="quiet" disabled={text === null || task.busy} onClick={copy}><Clipboard size={15} /> Copy</Button>
      <Button size="compact" disabled={!hasOutput || task.busy} onClick={save}><ArrowDownToLine size={15} /> Save</Button>
    </>} className="output-panel">
      {text !== null && <Editor label="Output text" className="output-editor" value={text} readOnly />}
      {file && <div className="file-picker ready-file"><CheckCircle2 size={26} /><div><strong>Output file ready</strong>
        <span>{file.bytes.toLocaleString()} bytes · Save to a location you choose</span></div></div>}
      {!hasOutput && <EmptyState icon={ArrowUpFromLine} title={task.busy ? 'Working…' : 'Output appears here'} busy={task.busy}>
        {task.busy ? 'Waiting for the local engine.' : 'Run an operation to view or save its result.'}
      </EmptyState>}
      {hasOutput && (note || reuse) && <div className="output-footer">
        {note && <p>{note}</p>}
        {reuse && <Button size="compact" variant="quiet" disabled={task.busy} onClick={reuse}>Use as input</Button>}
      </div>}
    </Panel>
  )
}

export function SecretInput({ label, value, change, disabled, type = 'password' }: {
  label: string; value: string; change: (value: string) => void; disabled?: boolean; type?: 'password' | 'text'
}) {
  return <label className="field"><span>{label}</span><input className="input" type={type} value={value} spellCheck={false}
    autoComplete="off" disabled={disabled} onChange={(event) => change(event.target.value)} /></label>
}

export function PemEditor({ label, value, change, task, ready }: {
  label: string; value: string; change: (value: string) => void; task: Task; ready: boolean
}) {
  const id = useId()
  function load() {
    void task.run(() => request('loadText', { kind: 'pem' }), 'Loading PEM key…', (result) => {
      if (result.data !== null) change(result.data)
    })
  }
  return <div className="field">
    <div className="toolbar"><label htmlFor={id}>{label}</label><Button size="compact" variant="quiet" disabled={!ready || task.busy}
      onClick={load}><FolderOpen size={14} /> Load PEM</Button></div>
    <Editor id={id} label={label} value={value} className="pem-editor" placeholder="Paste a PEM key…" disabled={task.busy}
      onChange={(event) => change(event.target.value)} />
  </div>
}

export function PackageView({ details, decrypt }: { details: PackageDetails; decrypt: boolean }) {
  const [selected, setSelected] = useState(0)
  const field = details.fields[selected] ?? details.fields[0]
  const bytes = details.fields.reduce((sum, item) => sum + item.bytes, 0)
  return <Panel title={decrypt ? 'Received package' : 'Encrypted package'} icon={ShieldCheck} className="package-panel" reveal>
    <div className="toolbar package-meta"><strong>{details.name}</strong><span>{bytes.toLocaleString()} bytes</span></div>
    <div role="group" aria-label="Package fields" className="package-fields">
      {details.fields.map((item, index) => <motion.button key={item.label} type="button" aria-pressed={item === field}
        whileTap={{ scale: 0.97 }} onClick={() => setSelected(index)}>
        <span>{item.label}</span><small>{item.bytes.toLocaleString()} B</small>
      </motion.button>)}
    </div>
    <p className="package-note"><strong>{field.label}</strong> · {field.bytes.toLocaleString()} {field.bytes === 1 ? 'byte' : 'bytes'}</p>
  </Panel>
}

const feedbackIcons = { ok: CheckCircle2, warning: TriangleAlert, error: XCircle, busy: LoaderCircle }

export function StatusBar({ feedback, ready }: { feedback: Feedback; ready: boolean }) {
  const Icon = feedbackIcons[feedback.status]
  return <footer className="status-bar">
    <div className="status-message" data-status={feedback.status} role="status">
      <Icon size={16} className={feedback.status === 'busy' ? 'spinner' : undefined} />
      <span>{feedback.message}</span>
    </div>
    <span className="engine-state"><span data-ready={ready} />{ready ? 'Local Python engine' : 'Python engine disconnected'}</span>
  </footer>
}

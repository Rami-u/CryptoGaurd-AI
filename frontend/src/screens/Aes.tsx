import { Eye, EyeOff, FileText, Fingerprint, LockKeyhole, Trash2, UnlockKeyhole } from 'lucide-react'
import { motion } from 'motion/react'
import { useEffect, useState } from 'react'
import { release, request, type Intent, type PasswordStrength, type Result, type Risk } from '../bridge'
import { Button, ToggleGroup } from '../components/ui'
import {
  ActionIcon, emptyPayload, OutputPanel, PackageView, PageTitle, Panel, PayloadEditor, payloadFields, SecretInput,
} from '../components/workspace'
import type { PageProps } from '../task'
import { directions, useEncryption, type TransferProps } from './encryption'

const passwordWait = 200
const strengthBars = { weak: 1, medium: 2, strong: 3 }
const nextSteps = {
  store: 'Save the output, clear the original text, and remember your password.',
  send: 'Share the password through a different channel than the encrypted text.',
  verify: 'Keep the password available for authenticated decryption.',
}

export function Aes({ ready, limits, report, transfer, consumeTransfer }: PageProps & TransferProps) {
  const form = useEncryption(report)
  const { task, payload, direction, output, changePayload, changeDirection, clearOutput, setOutput } = form
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [show, setShow] = useState(false)
  const [override, setOverride] = useState(false)
  const [risk, setRisk] = useState<Risk>('low')
  const [intent, setIntent] = useState<Intent>('store')
  const [assessment, setAssessment] = useState<Result<PasswordStrength> | null>(null)
  const decrypt = direction === 'decrypt'

  useEffect(() => {
    if (!transfer) return
    changePayload({ ...emptyPayload, text: transfer.text })
    changeDirection('encrypt')
    setRisk(transfer.risk)
    setIntent(transfer.intent)
    setAssessment(null)
    setOverride(false)
    consumeTransfer()
  }, [transfer, consumeTransfer])

  useEffect(() => {
    if (!ready || !password || decrypt) return
    let current = true
    const timer = window.setTimeout(() => {
      void request('password', { password, high_risk: risk === 'high' }).then((result) => {
        if (current) setAssessment(result)
      })
    }, passwordWait)
    return () => { current = false; window.clearTimeout(timer) }
  }, [decrypt, password, ready, risk])

  function changePassword(value: string) {
    clearOutput()
    setPassword(value)
    setAssessment(null)
    setOverride(false)
  }

  function clear() {
    changePayload(emptyPayload)
    changePassword('')
    setConfirm('')
    setShow(false)
    setRisk('low')
    setIntent('store')
    report({ status: 'ok', message: 'AES inputs cleared.' })
  }

  function run() {
    if (payload.mode === 'file' && !payload.file) {
      report({ status: 'error', message: 'Choose an input file first.' })
      return
    }
    clearOutput()
    void task.run(() => request('aes', { ...payloadFields(payload), password, decrypt }),
      decrypt ? 'Authenticating and decrypting…' : 'Deriving the key and encrypting…',
      (result) => setOutput(result.data), (stale) => release(stale.file?.token))
  }

  const strength = assessment?.data?.label
  const matches = Boolean(password) && password === confirm
  const canEncrypt = matches && assessment !== null && assessment.status !== 'error' && (strength !== 'weak' || override)
  const inputType = show ? 'text' : 'password'

  return <>
    <PageTitle title="AES encryption" description="Protect text or a file with a password and authenticated encryption." />
    <div className="workspace-grid">
      <Panel title="Input" icon={FileText} tools={<ToggleGroup label="AES operation" value={direction} choices={directions}
        change={changeDirection} disabled={task.busy} />}>
        <PayloadEditor value={payload} change={changePayload} task={task} scope="aes" ready={ready} encrypted={decrypt} label="AES input" />
        <div className="password-fields field-stack">
          <div className="password-row">
            <SecretInput label="Password" value={password} change={changePassword} type={inputType} disabled={task.busy} />
            <Button size="icon" variant="quiet" aria-label={show ? 'Hide passwords' : 'Show passwords'}
              title={show ? 'Hide passwords' : 'Show passwords'} aria-pressed={show} onClick={() => setShow(!show)}>
              {show ? <EyeOff size={17} /> : <Eye size={17} />}
            </Button>
          </div>
          {!decrypt && <>
            <SecretInput label="Confirm password to encrypt" value={confirm}
              change={(value) => { clearOutput(); setConfirm(value) }} type={inputType} disabled={task.busy} />
            {confirm && !matches && <p className="warning-copy">Passwords must match.</p>}
            <div className="strength" data-strength={strength ?? 'none'} aria-live="polite">
              <div className="toolbar"><span>Password strength</span>
                <strong>{strength ?? (password && ready ? assessment ? 'Unavailable' : 'Checking…' : '—')}</strong></div>
              <div className="strength-bars">{[1, 2, 3].map((section) => <motion.span key={section}
                animate={{ opacity: strength && section <= strengthBars[strength] ? 1 : 0.25 }} />)}</div>
              {assessment?.status !== 'ok' && assessment && <p className="warning-copy">{assessment.message}</p>}
              {assessment?.status === 'ok' && assessment.data?.hints.length ? <p className="muted">{assessment.data.hints.join(' ')}</p> : null}
            </div>
            {strength === 'weak' && <label className="checkbox"><input type="checkbox" checked={override}
              onChange={(event) => setOverride(event.target.checked)} disabled={task.busy} /> Use this password anyway</label>}
          </>}
        </div>
        <div className="action-row form-actions">
          <Button variant="primary" disabled={!ready || task.busy || (!decrypt && !canEncrypt)} onClick={run}>
            <ActionIcon icon={decrypt ? UnlockKeyhole : LockKeyhole} busy={task.busy} />{decrypt ? 'Decrypt' : 'Encrypt'}
          </Button>
          <Button variant="quiet" onClick={clear}><Trash2 size={15} /> Clear</Button>
        </div>
      </Panel>
      <div className="panel-stack">
        <OutputPanel text={output?.text ?? null} file={output?.file} kind={decrypt ? 'text' : 'package'} task={task}
          note={output && !decrypt ? nextSteps[intent] : undefined} reuse={output?.text ? form.useOutput : undefined} />
        <Panel title="AES-256-GCM" icon={Fingerprint}>
          <ol className="process-steps">
            <li><strong>Derive a key</strong><p>PBKDF2-HMAC-SHA256{limits ? ` · ${limits.pbkdf2_iterations.toLocaleString()} iterations` : ''}</p></li>
            <li><strong>Encrypt and authenticate</strong><p>A fresh salt and nonce are generated for each encryption.</p></li>
            <li><strong>Verify the tag</strong><p>Decryption returns data after the authentication check succeeds.</p></li>
          </ol>
        </Panel>
        {output && <PackageView details={output.package} decrypt={decrypt} />}
      </div>
    </div>
  </>
}

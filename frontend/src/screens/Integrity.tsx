import { FileText, Fingerprint, PenLine, ShieldCheck, Trash2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { release, request, type IntegrityMode } from '../bridge'
import { Button, SelectBox } from '../components/ui'
import {
  ActionIcon, Editor, emptyPayload, OutputPanel, PageTitle, Panel, PayloadEditor, payloadFields, PemEditor, SecretInput, type Payload,
} from '../components/workspace'
import { useTask, type PageProps } from '../task'
import type { TransferProps } from './encryption'

const modeNames: { value: IntegrityMode; label: string }[] = [
  { value: 'sha-256', label: 'SHA-256' }, { value: 'hmac-sha256', label: 'HMAC-SHA256' }, { value: 'rsa-pss', label: 'RSA-PSS' },
]
const modeHelp: Record<IntegrityMode, string> = {
  'sha-256': 'Compare a trusted SHA-256 digest to check for accidental changes.',
  'hmac-sha256': 'Use the same shared secret to compute and verify an HMAC tag.',
  'rsa-pss': 'Sign with the private key. Verify the signature with the public key.',
}

export function Integrity({ ready, report, transfer, consumeTransfer }: PageProps & TransferProps) {
  const [mode, setMode] = useState<IntegrityMode>('sha-256')
  const [payload, setPayload] = useState<Payload>(emptyPayload)
  const [secret, setSecret] = useState('')
  const [pem, setPem] = useState('')
  const [passphrase, setPassphrase] = useState('')
  const [expected, setExpected] = useState('')
  const [output, setOutput] = useState<string | boolean | null>(null)
  const task = useTask(report)
  const signature = mode === 'rsa-pss'
  const hmac = mode === 'hmac-sha256'

  useEffect(() => {
    if (!transfer) return
    const algorithm = transfer.algorithm
    if (algorithm === 'sha-256' || algorithm === 'hmac-sha256' || algorithm === 'rsa-pss') setMode(algorithm)
    changePayload({ ...emptyPayload, text: transfer.text })
    setExpected('')
    consumeTransfer()
  }, [transfer, consumeTransfer])

  function clearOutput() {
    task.invalidate()
    setOutput(null)
  }

  function changePayload(next: Payload) {
    if (next.file?.token !== payload.file?.token) release(payload.file?.token)
    clearOutput()
    setPayload(next)
  }

  function clear() {
    changePayload(emptyPayload)
    setSecret('')
    setPem('')
    setPassphrase('')
    setExpected('')
    report({ status: 'ok', message: 'Integrity inputs cleared.' })
  }

  function run(verify: boolean) {
    if (payload.mode === 'file' && !payload.file) {
      report({ status: 'error', message: 'Choose an input file first.' })
      return
    }
    clearOutput()
    void task.run(() => request('integrity', {
      ...payloadFields(payload), mode, key: hmac ? secret : pem, expected: verify ? expected : null, passphrase: passphrase || null,
    }), verify ? 'Verifying integrity…' : signature ? 'Signing message…' : 'Computing integrity value…', (result) => setOutput(result.data))
  }

  const displayed = typeof output === 'boolean' ? (output ? 'Match' : 'Mismatch') : output

  return <>
    <PageTitle title="Hash & sign" description="Create and verify SHA-256 digests, HMAC tags, or RSA-PSS signatures." />
    <div className="workspace-grid">
      <Panel title="Input" icon={FileText} tools={<SelectBox label="Integrity mode" choices={modeNames} value={mode}
        disabled={task.busy} change={(next) => { if (next !== mode) { clearOutput(); setMode(next); setExpected('') } }} />}>
        <div className="field-stack">
          <PayloadEditor value={payload} change={changePayload} task={task} scope="integrity" ready={ready} label="Integrity input" />
          {hmac && <SecretInput label="Shared HMAC secret" value={secret} change={(value) => { setSecret(value); clearOutput() }} disabled={task.busy} />}
          {signature && <>
            <PemEditor label="PEM key (private to sign, public to verify)" value={pem} ready={ready} task={task}
              change={(value) => { setPem(value); clearOutput() }} />
            <SecretInput label="Private-key passphrase (optional when signing)" value={passphrase}
              change={(value) => { setPassphrase(value); clearOutput() }} disabled={task.busy} />
          </>}
          <label className="field"><span>{signature ? 'Expected Base64 signature' : 'Expected hex value'}</span>
            <Editor label={signature ? 'Expected Base64 signature' : 'Expected hex value'} className="expected-editor" value={expected}
              onChange={(event) => { setExpected(event.target.value); clearOutput() }} disabled={task.busy} />
          </label>
          <div className="action-row">
            <Button variant="primary" disabled={!ready || task.busy} onClick={() => run(false)}>
              <ActionIcon icon={signature ? PenLine : Fingerprint} busy={task.busy} />{signature ? 'Sign' : 'Compute'}
            </Button>
            <Button disabled={!ready || task.busy} onClick={() => run(true)}><ShieldCheck size={16} /> Verify</Button>
            <Button variant="quiet" onClick={clear}><Trash2 size={15} /> Clear</Button>
          </div>
        </div>
      </Panel>
      <div className="panel-stack">
        <OutputPanel text={displayed} task={task} note={typeof output === 'string' ?
          `Share the ${hmac ? 'HMAC tag' : signature ? 'signature' : 'digest'} through a separate trusted channel.` : undefined} />
        <Panel title="Verification" icon={ShieldCheck}>
          <p className="technical-copy">{modeHelp[mode]}</p>
          {mode === 'sha-256' && <p className="muted">Use HMAC or a signature when you need to detect intentional tampering.</p>}
          {typeof output === 'boolean' && <p className={`verification-result ${output ? 'match' : 'mismatch'}`}>
            {output ? 'The check passed.' : 'The supplied value did not verify.'}
          </p>}
        </Panel>
      </div>
    </div>
  </>
}

import { BookOpen, Download, FileText, KeyRound, LockKeyhole, Shield, Trash2, UnlockKeyhole } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useEffect, useState } from 'react'
import { release, request } from '../bridge'
import { PlaybackControls, usePlayback } from '../components/playback'
import { Button, Modal, SelectBox, ToggleGroup } from '../components/ui'
import {
  ActionIcon, emptyPayload, OutputPanel, PackageView, PageTitle, Panel, PayloadEditor, payloadFields, PemEditor, SecretInput,
} from '../components/workspace'
import type { PageProps } from '../task'
import { directions, useEncryption, type TransferProps } from './encryption'

function Worksheet({ lines }: { lines: string[] }) {
  const steps = lines.slice(1)
  const player = usePlayback(steps.length)
  return <>
    <p className="inline-warning">{lines[0]}</p>
    <div className="worksheet-stage">
      <AnimatePresence mode="wait" initial={false}>
        <motion.p key={player.cursor} initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}
          transition={{ duration: 0.14 }}>{steps[player.cursor - 1] ?? 'Play or choose a step.'}</motion.p>
      </AnimatePresence>
    </div>
    <PlaybackControls player={player} />
    <ol className="worksheet-steps">{steps.map((line, index) => <li key={line}>
      <button type="button" aria-pressed={player.cursor === index + 1} onClick={() => player.seek(index + 1)}>{line}</button>
    </li>)}</ol>
  </>
}

export function Rsa({ ready, limits, report, transfer, consumeTransfer }: PageProps & TransferProps) {
  const form = useEncryption(report)
  const { task, payload, direction, output, changePayload, changeDirection, clearOutput, setOutput } = form
  const [mode, setMode] = useState<'hybrid' | 'direct'>('hybrid')
  const [publicKey, setPublicKey] = useState('')
  const [privateKey, setPrivateKey] = useState('')
  const [passphrase, setPassphrase] = useState('')
  const [keysOpen, setKeysOpen] = useState(false)
  const [worksheet, setWorksheet] = useState<string[] | null>(null)
  const decrypt = direction === 'decrypt'
  const direct = mode === 'direct'

  useEffect(() => {
    if (!transfer) return
    changePayload({ ...emptyPayload, text: transfer.text })
    changeDirection('encrypt')
    setMode('hybrid')
    consumeTransfer()
  }, [transfer, consumeTransfer])

  function clear() {
    changePayload(emptyPayload)
    setPublicKey('')
    setPrivateKey('')
    setPassphrase('')
    report({ status: 'ok', message: 'RSA inputs cleared.' })
  }

  function run() {
    if (payload.mode === 'file' && !payload.file) {
      report({ status: 'error', message: 'Choose an input file first.' })
      return
    }
    clearOutput()
    void task.run(() => request('rsa', {
      ...payloadFields(payload), key: decrypt ? privateKey : publicKey, passphrase: passphrase || null, decrypt, direct,
    }), decrypt ? 'Decrypting with the private key…' : 'Encrypting for the recipient…',
    (result) => setOutput(result.data), (stale) => release(stale.file?.token))
  }

  function generate() {
    void task.run(() => request('keyPair', { passphrase: passphrase || null }), 'Generating an RSA key pair…', (result) => {
      if (result.data) {
        const [secret, shared] = result.data
        setPrivateKey(secret)
        setPublicKey(shared)
        clearOutput()
      }
    })
  }

  function exportKey(text: string) {
    void task.run(() => request('saveText', { text, kind: 'pem' }), 'Exporting the selected key…')
  }

  const rsaModes = [
    { value: 'hybrid' as const, label: 'Hybrid RSA' },
    { value: 'direct' as const, label: limits ? `Direct OAEP · ${limits.direct_bytes} bytes` : 'Direct OAEP demo' },
  ]

  return <>
    <PageTitle title="RSA encryption" description="Encrypt for a recipient using their public key. Decrypt using the private key." />
    <div className="workspace-grid">
      <Panel title="Input" icon={FileText} tools={<ToggleGroup label="RSA operation" value={direction} choices={directions}
        change={changeDirection} disabled={task.busy} />}>
        <div className="field-stack">
          <PayloadEditor value={payload} change={changePayload} task={task} scope="rsa" ready={ready} encrypted={decrypt} label="RSA input" />
          <div className="toolbar mode-row"><span>Encryption mode</span><SelectBox label="RSA mode" value={mode} choices={rsaModes}
            disabled={task.busy} change={(next) => { if (next !== mode) { clearOutput(); setMode(next) } }} /></div>
          <div className="key-summary">
            <KeyRound size={20} /><div><strong>{decrypt ? 'Recipient private key' : 'Recipient public key'}</strong>
              <span>{(decrypt ? privateKey : publicKey) ? 'PEM ready' : 'Paste, load, or generate a PEM key.'}</span></div>
            <Button size="compact" onClick={() => setKeysOpen(true)} disabled={task.busy}>Manage keys</Button>
          </div>
          <div className="action-row">
            <Button variant="primary" onClick={run} disabled={!ready || task.busy}><ActionIcon icon={decrypt ? UnlockKeyhole : LockKeyhole} busy={task.busy} />
              {decrypt ? 'Decrypt' : 'Encrypt'}</Button>
            <Button variant="quiet" onClick={clear}><Trash2 size={15} /> Clear</Button>
          </div>
        </div>
      </Panel>
      <div className="panel-stack">
        <OutputPanel text={output?.text ?? null} file={output?.file} kind={decrypt ? 'text' : 'package'} task={task}
          note={output && !decrypt ? 'Send only the encrypted output. The recipient decrypts with their private key.' : undefined}
          reuse={output?.text ? form.useOutput : undefined} />
        <Panel title={direct ? 'Direct RSA' : 'Hybrid RSA'} icon={Shield}>
          <ol className="process-steps">
            {direct ? <li><strong>One OAEP block</strong><p>{limits ? `The ${limits.rsa_bits}-bit key fits up to ${limits.direct_bytes} bytes with OAEP and SHA-256.` : 'A small input is encrypted with OAEP and SHA-256.'}</p></li> : <>
              <li><strong>Wrap a random AES key</strong><p>RSA-OAEP protects the session key for the recipient.</p></li>
              <li><strong>Protect the data</strong><p>AES-GCM encrypts and authenticates the message or file.</p></li>
            </>}
          </ol>
          <Button size="compact" variant="quiet" disabled={!ready || task.busy} onClick={() => {
            void task.run(() => request('rsaMath', {}), 'Loading the RSA worksheet…', (result) => setWorksheet(result.data))
          }}><BookOpen size={16} /> Learn RSA math</Button>
        </Panel>
        {output && <PackageView details={output.package} decrypt={decrypt} />}
      </div>
    </div>
    <Modal open={keysOpen} change={setKeysOpen} title="Manage RSA keys" description="Load PEM keys or generate a pair for the recipient.">
      <div className="pem-grid">
        <PemEditor label="Public key" value={publicKey} change={(value) => { setPublicKey(value); clearOutput() }} task={task} ready={ready} />
        <PemEditor label="Private key" value={privateKey} change={(value) => { setPrivateKey(value); clearOutput() }} task={task} ready={ready} />
      </div>
      <SecretInput label="Private-key passphrase (optional)" value={passphrase} disabled={task.busy}
        change={(value) => { setPassphrase(value); clearOutput() }} />
      <div className="action-row form-actions">
        <Button variant="primary" onClick={generate} disabled={!ready || task.busy}><ActionIcon icon={KeyRound} busy={task.busy} /> Generate key pair</Button>
        <Button disabled={!publicKey.trim() || task.busy || !ready} onClick={() => exportKey(publicKey)}><Download size={15} /> Export public</Button>
        <Button disabled={!privateKey.trim() || task.busy || !ready} onClick={() => exportKey(privateKey)}><Download size={15} /> Export private</Button>
      </div>
    </Modal>
    <Modal open={worksheet !== null} change={(open) => { if (!open) setWorksheet(null) }} title="Textbook RSA worksheet"
      description="Follow the Python-computed arithmetic with a small example.">
      {worksheet && <Worksheet lines={worksheet} />}
    </Modal>
  </>
}

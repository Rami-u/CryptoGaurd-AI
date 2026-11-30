export type Status = 'ok' | 'warning' | 'error'
export type Feedback = { status: Status | 'busy'; message: string }
export type Result<T> = { status: Status; message: string; data: T | null }

export type Risk = 'low' | 'medium' | 'high'
export type Intent = 'store' | 'send' | 'verify'
export type Goal = 'accidental' | 'tampering' | 'author'
export type IntegrityMode = 'sha-256' | 'hmac-sha256' | 'rsa-pss'
export type ClassicalAlgorithm = 'Caesar' | 'Vigenere'
export type FileScope = 'aes' | 'rsa' | 'integrity'
export type TextKind = 'text' | 'pem' | 'package'

export interface Limits {
  caesar_shift: number
  rsa_bits: number
  direct_bytes: number
  pbkdf2_iterations: number
}

export interface Finding {
  kind: string
  start: number
  end: number
  severity: Risk
  message: string
}

export interface RiskReport {
  level: Risk
  findings: Finding[]
  ml_level: Risk | null
  ml_probabilities: Partial<Record<Risk, number>>
  reasons: string[]
}

export interface Scan {
  token: string
  report: RiskReport
}

export interface Recommendation {
  algorithm: IntegrityMode | 'aes-256-gcm' | 'rsa-hybrid' | 'none'
  tab: 'AES' | 'RSA' | 'Hash / Sign' | 'Smart Scan'
  rationale: string
  warnings: string[]
}

export interface PasswordStrength {
  label: 'weak' | 'medium' | 'strong'
  score: number
  hints: string[]
}

export interface LetterStep {
  source: string
  target: string
  shift: number | null
  key_letter: string | null
}

export interface ClassicalTrace {
  output: string
  alphabet: string
  rows: string[]
  steps: LetterStep[]
  character_count: number
}

export type Candidate = [shift: number, plaintext: string, score: number]
export type FileSelection = { token: string; name: string }
export type FileOutput = { token: string; bytes: number }
export type PackageDetails = { name: string; fields: { label: string; bytes: number }[] }
export type EncryptionOutput = { text: string | null; file: FileOutput | null; package: PackageDetails }

export interface Benchmark {
  operation: string
  size: string
  median_ms: number | null
  status: string
  cpu: string
  python: string
  trials: number
}

type Empty = Record<string, never>
type Payload = { text: string; file: string | null }

interface Actions {
  initialize: [Empty, Limits]
  scan: [{ text: string }, Scan]
  recommend: [{ token: string; intent: Intent; goal: Goal | null }, Recommendation]
  traceClassical: [{ text: string; algorithm: ClassicalAlgorithm; key: string; decrypt: boolean }, ClassicalTrace]
  breakCaesar: [{ text: string }, Candidate[]]
  password: [{ password: string; high_risk: boolean }, PasswordStrength]
  aes: [Payload & { password: string; decrypt: boolean }, EncryptionOutput]
  rsa: [Payload & { key: string; passphrase: string | null; decrypt: boolean; direct: boolean }, EncryptionOutput]
  keyPair: [{ passphrase: string | null }, [privateKey: string, publicKey: string]]
  rsaMath: [Empty, string[]]
  integrity: [Payload & { mode: IntegrityMode; key: string; passphrase: string | null; expected: string | null }, string | boolean]
  chooseFile: [{ scope: FileScope; encrypted: boolean }, FileSelection]
  loadText: [{ kind: TextKind }, string]
  saveText: [{ text: string; kind: TextKind }, null]
  saveFile: [{ token: string }, null]
  release: [{ token: string }, null]
  benchmarks: [Empty, Benchmark[]]
}

declare global {
  interface Window {
    pywebview?: { api: { request: (action: string, fields: object) => Promise<Result<unknown>> } }
  }
}

const unavailable = 'Open the CryptoGuard desktop launcher to connect to Python.'

export async function request<K extends keyof Actions>(action: K, fields: Actions[K][0]): Promise<Result<Actions[K][1]>> {
  const api = window.pywebview?.api
  if (!api?.request) return { status: 'error', message: unavailable, data: null }
  try {
    return await api.request(action, fields) as Result<Actions[K][1]>
  } catch {
    return { status: 'error', message: 'Python did not complete the request. Try again.', data: null }
  }
}

export function onBridgeReady(callback: () => void, onTimeout: () => void): () => void {
  if (window.pywebview?.api?.request) {
    callback()
    return () => undefined
  }
  const ready = () => {
    window.clearTimeout(timer)
    callback()
  }
  const timer = window.setTimeout(onTimeout, 5000)
  window.addEventListener('pywebviewready', ready, { once: true })
  return () => {
    window.clearTimeout(timer)
    window.removeEventListener('pywebviewready', ready)
  }
}

export function release(token?: string): void {
  if (token) void request('release', { token })
}

export async function copyText(text: string): Promise<Result<null>> {
  const copied: Result<null> = { status: 'ok', message: 'Copied to the clipboard.', data: null }
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text)
      return copied
    }
  } catch {
    // Embedded WebView2 documents can need the selection-based clipboard command.
  }
  const active = document.activeElement instanceof HTMLElement ? document.activeElement : null
  const field = document.createElement('textarea')
  field.value = text
  field.className = 'clipboard-field'
  document.body.append(field)
  try {
    field.select()
    if (document.execCommand('copy')) return copied
  } finally {
    field.remove()
    active?.focus()
  }
  return { status: 'error', message: 'Could not copy. You can select the output and copy it manually.', data: null }
}

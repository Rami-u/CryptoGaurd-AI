import { useState } from 'react'
import { release, type EncryptionOutput } from '../bridge'
import { emptyPayload, type Payload } from '../components/workspace'
import { useTask, type PageProps } from '../task'
import type { Transfer } from './SmartScan'

export type TransferProps = { transfer: Transfer | null; consumeTransfer: () => void }
export type CipherDirection = 'encrypt' | 'decrypt'
export const directions: { value: CipherDirection; label: string }[] = [
  { value: 'encrypt', label: 'Encrypt' }, { value: 'decrypt', label: 'Decrypt' },
]

export function useEncryption(report: PageProps['report']) {
  const task = useTask(report)
  const [payload, setPayload] = useState<Payload>(emptyPayload)
  const [direction, setDirection] = useState<CipherDirection>('encrypt')
  const [output, setOutput] = useState<EncryptionOutput | null>(null)

  function clearOutput() {
    task.invalidate()
    release(output?.file?.token)
    setOutput(null)
  }

  function changePayload(next: Payload) {
    if (payload.file?.token !== next.file?.token) release(payload.file?.token)
    setPayload(next)
    clearOutput()
  }

  function changeDirection(next: CipherDirection) {
    if (direction !== next) {
      setDirection(next)
      clearOutput()
    }
  }

  function useOutput() {
    const text = output?.text
    if (text == null) return
    changePayload({ ...emptyPayload, text })
    setDirection(direction === 'encrypt' ? 'decrypt' : 'encrypt')
  }

  return { task, payload, changePayload, direction, changeDirection, output, setOutput, clearOutput, useOutput }
}

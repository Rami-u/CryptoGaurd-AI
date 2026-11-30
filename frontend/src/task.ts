import { useCallback, useRef, useState } from 'react'
import type { Feedback, Limits, Result } from './bridge'

export interface PageProps {
  ready: boolean
  limits: Limits | null
  report: (feedback: Feedback) => void
}

export function useTask(report: PageProps['report']) {
  const [busy, setBusy] = useState(false)
  const pending = useRef(false)
  const revision = useRef(0)
  const invalidate = useCallback(() => { revision.current += 1 }, [])

  async function run<T>(
    work: () => Promise<Result<T>>,
    message: string,
    apply?: (result: Result<T>) => void,
    discard?: (data: T) => void,
  ) {
    if (pending.current) return
    pending.current = true
    const snapshot = revision.current
    setBusy(true)
    report({ status: 'busy', message })
    let result: Result<T>
    try {
      result = await work()
    } catch {
      result = { status: 'error', message: 'The action could not be completed.', data: null }
    } finally {
      pending.current = false
      setBusy(false)
    }
    if (snapshot !== revision.current) {
      if (result.data !== null) discard?.(result.data)
      return
    }
    report(result)
    apply?.(result)
  }

  return { busy, run, invalidate }
}

export type Task = ReturnType<typeof useTask>

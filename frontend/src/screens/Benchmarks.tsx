import { BarChart3, Timer } from 'lucide-react'
import { motion } from 'motion/react'
import { useEffect, useState } from 'react'
import { request, type Benchmark } from '../bridge'
import { SelectBox } from '../components/ui'
import { EmptyState, PageTitle, Panel } from '../components/workspace'
import type { PageProps } from '../task'

export function Benchmarks({ ready, report, active }: PageProps & { active: boolean }) {
  const [rows, setRows] = useState<Benchmark[] | null>(null)
  const [size, setSize] = useState('')
  const [selected, setSelected] = useState('')

  useEffect(() => {
    if (!ready || !active || rows !== null) return
    let current = true
    void request('benchmarks', {}).then((result) => {
      if (!current) return
      setRows(result.data ?? [])
      if (result.status !== 'ok') report(result)
    })
    return () => { current = false }
  }, [active, ready, report, rows])

  const choices = Array.from(new Set((rows ?? []).map((row) => row.size)), (value) => ({ value, label: value }))
  const currentSize = size || choices.find((choice) => choice.value === '1 MB')?.value || choices[0]?.value || ''
  const shown = (rows ?? []).filter((row) => row.size === currentSize)
  const best = Math.max(1, ...shown.map((row) => row.median_ms ?? 0))
  const current = shown.find((row) => row.operation === selected) ?? shown[0]

  return <>
    <PageTitle title="Benchmarks" description="Explore recorded Python timings for password derivation, AES, and RSA." />
    <div className="workspace-grid benchmark-grid">
      <Panel title="Median time" icon={BarChart3} tools={choices.length > 0 && <SelectBox label="Benchmark input size" choices={choices}
        value={currentSize} change={(next) => { setSize(next); setSelected('') }} />}>
        {shown.length ? <ul className="benchmark-bars">
          {shown.map((row) => <li key={row.operation}><button type="button" onClick={() => setSelected(row.operation)} aria-pressed={row === current}>
            <span className="toolbar"><strong>{row.operation}</strong><span className="benchmark-value">
              {row.median_ms === null ? row.status : `${row.median_ms.toFixed(3)} ms`}
            </span></span>
            <span className="benchmark-track"><motion.span initial={{ width: 0 }}
              animate={{ width: `${(row.median_ms ?? 0) / best * 100}%` }} /></span>
          </button></li>)}
        </ul> : <EmptyState icon={BarChart3} title={rows ? 'No recorded measurements' : 'Loading recorded timings'}>
          Select an input size when the measurements are available.
        </EmptyState>}
      </Panel>
      <Panel title="Measurement details" icon={Timer} className="measurement-panel" reveal>
        {current && <dl className="measurement">
          <dt>Operation</dt><dd>{current.operation}</dd><dt>Input size</dt><dd>{current.size}</dd>
          <dt>Samples</dt><dd>{current.trials}</dd><dt>Python</dt><dd>{current.python}</dd><dt>CPU</dt><dd>{current.cpu}</dd>
        </dl>}
        <p className="muted">These are the recorded T29 measurements. AES round trips include password derivation. RSA key generation is outside the timed operation.</p>
      </Panel>
    </div>
  </>
}

import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { Button, SelectBox } from './ui'

const speeds = ['0.5', '1', '2', '4'] as const
const speedChoices = speeds.map((value) => ({ value, label: `${value}×` }))
const stepDuration = 540

export function usePlayback(length: number, active = true) {
  const [cursor, setCursor] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState<typeof speeds[number]>('1')
  const reset = useCallback(() => { setPlaying(false); setCursor(0) }, [])
  const current = Math.min(cursor, length)

  useEffect(() => {
    if (!active || !playing || current >= length) return
    const timer = window.setTimeout(() => {
      setCursor(current + 1)
      if (current + 1 === length) setPlaying(false)
    }, stepDuration / Number(speed))
    return () => window.clearTimeout(timer)
  }, [active, current, length, playing, speed])

  function seek(index: number) {
    setCursor(Math.max(0, Math.min(index, length)))
    setPlaying(false)
  }

  function toggle() {
    if (playing) setPlaying(false)
    else {
      if (current >= length) setCursor(0)
      setPlaying(true)
    }
  }

  return { cursor: current, speed, setSpeed, playing, reset, seek, toggle, length }
}

export function PlaybackControls({ player }: { player: ReturnType<typeof usePlayback> }) {
  const { cursor, playing, toggle, seek, reset, length, speed, setSpeed } = player
  return <div className="playback-controls">
    <div className="playback-buttons">
      <Button size="icon" variant="primary" onClick={toggle} disabled={!length} aria-label={playing ? 'Pause' : 'Play'}
        title={playing ? 'Pause' : 'Play'}>{playing ? <Pause size={17} /> : <Play size={17} />}</Button>
      <Button size="icon" variant="quiet" aria-label="Previous step" title="Previous step" disabled={cursor === 0}
        onClick={() => seek(cursor - 1)}><ChevronLeft size={18} /></Button>
      <Button size="icon" variant="quiet" aria-label="Next step" title="Next step" disabled={cursor >= length}
        onClick={() => seek(cursor + 1)}><ChevronRight size={18} /></Button>
      <Button size="icon" variant="quiet" aria-label="Reset playback" title="Reset playback" onClick={reset}
        disabled={!length}><RotateCcw size={16} /></Button>
    </div>
    <input type="range" min={0} max={Math.max(length, 1)} value={cursor} aria-label="Playback position" disabled={!length}
      onChange={(event) => seek(Number(event.target.value))} />
    <span className="step-count">{cursor} / {length}</span>
    <SelectBox label="Playback speed" choices={speedChoices} value={speed} change={setSpeed} disabled={!length} />
  </div>
}

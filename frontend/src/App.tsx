import {
  BarChart3, Binary, Fingerprint, KeyRound, LockKeyhole, Moon, PanelLeftClose, PanelLeftOpen, ScanLine, ShieldCheck, Sun, TriangleAlert,
} from 'lucide-react'
import { AnimatePresence, MotionConfig, motion } from 'motion/react'
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { onBridgeReady, request, type Feedback, type Limits } from './bridge'
import { Button } from './components/ui'
import { StatusBar } from './components/workspace'
import { Aes } from './screens/Aes'
import { Benchmarks } from './screens/Benchmarks'
import { Classical } from './screens/Classical'
import { Integrity } from './screens/Integrity'
import { Rsa } from './screens/Rsa'
import { SmartScan, type Transfer } from './screens/SmartScan'

const pages = [
  { id: 'scan', label: 'Smart Scan', icon: ScanLine }, { id: 'classical', label: 'Classical', icon: Binary },
  { id: 'aes', label: 'AES', icon: LockKeyhole }, { id: 'rsa', label: 'RSA', icon: KeyRound },
  { id: 'integrity', label: 'Hash & sign', icon: Fingerprint }, { id: 'benchmarks', label: 'Benchmarks', icon: BarChart3 },
] as const
type Page = typeof pages[number]['id']
const waiting: Feedback = { status: 'busy', message: 'Connecting to the desktop engine…' }

function Workspace({ active, children }: { active: boolean; children: ReactNode }) {
  return <motion.section className="workspace" hidden={!active} initial={false} animate={{ opacity: active ? 1 : 0, y: active ? 0 : 6 }}
    transition={{ duration: 0.2, ease: 'easeOut' }}>{children}</motion.section>
}

export function App() {
  const [page, setPage] = useState<Page>('scan')
  const [collapsed, setCollapsed] = useState(false)
  const [theme, setTheme] = useState<'dark' | 'light'>('dark')
  const [limits, setLimits] = useState<Limits | null>(null)
  const [startup, setStartup] = useState<Feedback>(waiting)
  const [pageFeedback, setPageFeedback] = useState<Partial<Record<Page, Feedback>>>({})
  const [transfer, setTransfer] = useState<{ page: Page; data: Transfer } | null>(null)
  const scroll = useRef<HTMLElement>(null)
  const ready = limits !== null

  useEffect(() => { document.documentElement.dataset.theme = theme }, [theme])
  useEffect(() => {
    let current = true
    const disconnect = onBridgeReady(() => {
      void request('initialize', {}).then((result) => {
        if (!current) return
        setLimits(result.data)
        setStartup(result)
      })
    }, () => setStartup({ status: 'warning', message: 'Launch the desktop window to connect to Python.' }))
    return () => { current = false; disconnect() }
  }, [])

  const reports = useMemo(() => Object.fromEntries(pages.map(({ id }) => [id, (feedback: Feedback) => {
    setPageFeedback((previous) => ({ ...previous, [id]: feedback }))
  }])) as Record<Page, (feedback: Feedback) => void>, [])
  const consumeTransfer = useCallback(() => setTransfer(null), [])

  function openPage(next: Page) {
    if (next !== page) {
      setPage(next)
      scroll.current?.scrollTo({ top: 0 })
    }
  }

  function routeRecommendation(data: Transfer) {
    const next = data.algorithm === 'aes-256-gcm' ? 'aes' : data.algorithm === 'rsa-hybrid' ? 'rsa' : 'integrity'
    setTransfer({ page: next, data })
    reports[next]({ status: 'ok', message: 'Input received from Smart Scan.' })
    openPage(next)
  }

  function propsFor(id: Page) { return { ready, limits, report: reports[id] } }
  function transferFor(id: Page) { return { transfer: transfer?.page === id ? transfer.data : null, consumeTransfer } }
  const CollapseIcon = collapsed ? PanelLeftOpen : PanelLeftClose
  const ThemeIcon = theme === 'dark' ? Sun : Moon
  const themeLabel = theme === 'dark' ? 'Light theme' : 'Dark theme'

  return <MotionConfig reducedMotion="user" transition={{ duration: 0.2 }}>
    <div className="app-shell">
      <div className="app-body">
        <motion.aside className="sidebar" data-collapsed={collapsed} initial={false} animate={{ width: collapsed ? 76 : 224 }}
          transition={{ duration: 0.23, ease: 'easeInOut' }}>
          <div className="brand"><div className="brand-mark"><ShieldCheck size={22} /></div>
            <AnimatePresence initial={false}>{!collapsed && <motion.span className="brand-name" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>
              CryptoGuard <span>AI</span>
            </motion.span>}</AnimatePresence>
          </div>
          <nav className="workspace-nav" aria-label="Workspaces">
            {pages.map(({ id, label, icon: Icon }) => <button type="button" className="nav-button" key={id}
              data-active={page === id} aria-current={page === id ? 'page' : undefined} title={collapsed ? label : undefined}
              aria-label={label} onClick={() => openPage(id)}>
              {page === id && <motion.span className="nav-highlight" layoutId="active-workspace" />}
              <Icon size={19} aria-hidden="true" />
              <AnimatePresence initial={false}>{!collapsed && <motion.span className="nav-label" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}>{label}</motion.span>}</AnimatePresence>
            </button>)}
          </nav>
          <div className="sidebar-footer">
            <Button variant="quiet" className="sidebar-control" size={collapsed ? 'icon' : 'normal'} title={themeLabel} aria-label={themeLabel}
              onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}><ThemeIcon size={18} />{!collapsed && <span>{themeLabel}</span>}</Button>
            <Button variant="quiet" className="sidebar-control" size={collapsed ? 'icon' : 'normal'}
              title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} aria-expanded={!collapsed}
              onClick={() => setCollapsed(!collapsed)}><CollapseIcon size={18} />{!collapsed && <span>Collapse sidebar</span>}</Button>
          </div>
        </motion.aside>
        <main ref={scroll} className="workspace-scroll">
          <div className="workspace-container">
            {ready && startup.status === 'warning' && <div className="startup-warning"><TriangleAlert size={17} /> {startup.message}</div>}
            <Workspace active={page === 'scan'}><SmartScan {...propsFor('scan')} apply={routeRecommendation} /></Workspace>
            <Workspace active={page === 'classical'}><Classical {...propsFor('classical')} active={page === 'classical'} /></Workspace>
            <Workspace active={page === 'aes'}><Aes {...propsFor('aes')} {...transferFor('aes')} /></Workspace>
            <Workspace active={page === 'rsa'}><Rsa {...propsFor('rsa')} {...transferFor('rsa')} /></Workspace>
            <Workspace active={page === 'integrity'}><Integrity {...propsFor('integrity')} {...transferFor('integrity')} /></Workspace>
            <Workspace active={page === 'benchmarks'}><Benchmarks {...propsFor('benchmarks')} active={page === 'benchmarks'} /></Workspace>
          </div>
        </main>
      </div>
      <StatusBar feedback={pageFeedback[page] ?? startup} ready={ready} />
    </div>
  </MotionConfig>
}

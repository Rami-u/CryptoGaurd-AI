import {
  BarChart3, Binary, Fingerprint, KeyRound, LockKeyhole, Moon, PanelLeftClose, PanelLeftOpen, ScanLine, Sun, TriangleAlert,
} from 'lucide-react'
import { AnimatePresence, MotionConfig, motion } from 'motion/react'
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { onBridgeReady, request, type Feedback, type Limits } from './bridge'
import { BrandMark, StartupReveal, WorkspaceLighting } from './components/desktop-effects'
import { Button, WorkspaceActivity } from './components/ui'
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
const workspaceMotion = { active: { opacity: 1, y: 0 }, inactive: { opacity: 0, y: 7 } }

function workspaceFromLocation(): Page {
  const route = window.location.hash.slice(1)
  return pages.find(({ id }) => id === route)?.id ?? 'scan'
}

function Workspace({ active, outgoing, onExit, children }: {
  active: boolean; outgoing: boolean; onExit: () => void; children: ReactNode
}) {
  // Keep stateful forms mounted while hiding inactive workspaces from keyboard focus.
  return <motion.section className="workspace" hidden={!active && !outgoing} inert={!active} data-outgoing={outgoing}
    variants={workspaceMotion} initial={false} animate={active ? 'active' : 'inactive'}
    transition={{ duration: active ? 0.26 : 0.16, ease: 'easeOut' }}
    onAnimationComplete={(state) => { if (outgoing && state === 'inactive') onExit() }}>
    <WorkspaceActivity.Provider value={active}>{children}</WorkspaceActivity.Provider>
  </motion.section>
}

export function App() {
  const [{ page, outgoing }, setNavigation] = useState<{ page: Page; outgoing: Page | null }>(() => ({
    page: workspaceFromLocation(), outgoing: null,
  }))
  const [collapsed, setCollapsed] = useState(false)
  const [theme, setTheme] = useState<'dark' | 'light'>('dark')
  const [limits, setLimits] = useState<Limits | null>(null)
  const [startup, setStartup] = useState<Feedback>(waiting)
  const [startupDismissed, setStartupDismissed] = useState(false)
  const [pageFeedback, setPageFeedback] = useState<Partial<Record<Page, Feedback>>>({})
  const [transfer, setTransfer] = useState<{ page: Page; data: Transfer } | null>(null)
  const lightingSurface = useRef<HTMLDivElement>(null)
  const scroll = useRef<HTMLElement>(null)
  const ready = limits !== null
  const showStartup = startup.status === 'busy' && !startupDismissed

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

  const selectWorkspace = useCallback((next: Page) => {
    setNavigation((current) => current.page === next ? current : { page: next, outgoing: current.page })
  }, [])

  useEffect(() => {
    const onHashChange = () => selectWorkspace(workspaceFromLocation())
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [selectWorkspace])

  useLayoutEffect(() => { if (scroll.current) scroll.current.scrollTop = 0 }, [page])

  function openPage(next: Page) {
    if (next === page) return
    window.location.hash = next
    selectWorkspace(next)
  }

  function finishExit(id: Page) {
    setNavigation((current) => current.outgoing === id ? { ...current, outgoing: null } : current)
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
  const workspaces: Record<Page, ReactNode> = {
    scan: <SmartScan {...propsFor('scan')} apply={routeRecommendation} />,
    classical: <Classical {...propsFor('classical')} active={page === 'classical'} />,
    aes: <Aes {...propsFor('aes')} {...transferFor('aes')} />,
    rsa: <Rsa {...propsFor('rsa')} {...transferFor('rsa')} />,
    integrity: <Integrity {...propsFor('integrity')} {...transferFor('integrity')} />,
    benchmarks: <Benchmarks {...propsFor('benchmarks')} active={page === 'benchmarks'} />,
  }

  function dismissStartup() { if (showStartup) setStartupDismissed(true) }

  return <MotionConfig reducedMotion="user" transition={{ duration: 0.2 }}>
    <div className="app-shell" onPointerDownCapture={dismissStartup} onFocusCapture={dismissStartup}>
      <div className="app-body">
        <motion.aside className="sidebar" data-collapsed={collapsed} initial={false} animate={{ width: collapsed ? 76 : 224 }}
          transition={{ duration: 0.23, ease: 'easeInOut' }}>
          <div className="brand"><BrandMark />
            <motion.span className="brand-name" initial={false} animate={{ opacity: collapsed ? 0 : 1, x: collapsed ? -5 : 0 }}>
              CryptoGuard <span>AI</span>
            </motion.span>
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
            <Button variant="quiet" className="sidebar-control collapse-control" size={collapsed ? 'icon' : 'normal'}
              title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} aria-expanded={!collapsed}
              onClick={() => setCollapsed(!collapsed)}><CollapseIcon size={18} />{!collapsed && <span>Collapse sidebar</span>}</Button>
          </div>
        </motion.aside>
        <div className="workspace-area" ref={lightingSurface}>
          <WorkspaceLighting surface={lightingSurface} />
          <main ref={scroll} className="workspace-scroll">
            <div className="workspace-container">
              {ready && startup.status === 'warning' && <div className="startup-warning"><TriangleAlert size={17} /> {startup.message}</div>}
              <div className="workspace-pages">
                {pages.map(({ id }) => <Workspace key={id} active={page === id} outgoing={outgoing === id} onExit={() => finishExit(id)}>
                  {workspaces[id]}
                </Workspace>)}
              </div>
            </div>
          </main>
        </div>
      </div>
      <StatusBar feedback={pageFeedback[page] ?? startup} ready={ready} />
      <StartupReveal visible={showStartup} message={startup.message} />
    </div>
  </MotionConfig>
}

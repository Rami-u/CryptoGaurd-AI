import { ShieldCheck } from 'lucide-react'
import { AnimatePresence, motion, useReducedMotion, useSpring } from 'motion/react'
import { useEffect, type RefObject } from 'react'

export function BrandMark() {
  return <span className="brand-mark" aria-hidden="true"><ShieldCheck size={22} strokeWidth={1.65} /></span>
}

export function WorkspaceLighting({ surface }: { surface: RefObject<HTMLElement | null> }) {
  const reduceMotion = useReducedMotion()
  const x = useSpring(0, { stiffness: 170, damping: 32 })
  const y = useSpring(0, { stiffness: 170, damping: 32 })
  const opacity = useSpring(0, { stiffness: 190, damping: 26 })

  useEffect(() => {
    const area = surface.current
    if (!area || reduceMotion) return
    const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)')
    let tracking = false

    function fade() {
      tracking = false
      opacity.set(0)
    }

    function follow(event: PointerEvent) {
      if (!area || !finePointer.matches || event.pointerType === 'touch') return
      const bounds = area.getBoundingClientRect()
      const left = event.clientX - bounds.left
      const top = event.clientY - bounds.top
      if (tracking) {
        x.set(left)
        y.set(top)
      } else {
        x.jump(left)
        y.jump(top)
        tracking = true
      }
      opacity.set(1)
    }

    // Motion values update one light layer without rerendering the workspaces.
    area.addEventListener('pointermove', follow, { passive: true })
    area.addEventListener('pointerleave', fade)
    window.addEventListener('blur', fade)
    finePointer.addEventListener('change', fade)
    return () => {
      area.removeEventListener('pointermove', follow)
      area.removeEventListener('pointerleave', fade)
      window.removeEventListener('blur', fade)
      finePointer.removeEventListener('change', fade)
      opacity.jump(0)
    }
  }, [opacity, reduceMotion, surface, x, y])

  return <div className="workspace-lighting" aria-hidden="true">
    {/* Static light and linework stay visible with touch and reduced motion. */}
    {!reduceMotion && <motion.div className="pointer-light" style={{ x, y, opacity }} />}
  </div>
}

export function StartupReveal({ visible, message }: { visible: boolean; message: string }) {
  const reduceMotion = useReducedMotion()
  return <AnimatePresence>
    {visible && <motion.div className="startup-reveal" initial={{ opacity: 1 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
      transition={{ duration: reduceMotion ? 0 : 0.24, ease: 'easeOut' }} aria-hidden="true">
      <motion.div className="startup-identity" initial={reduceMotion ? false : { opacity: 0, y: 9, scale: 0.98 }}
        animate={{ opacity: 1, y: 0, scale: 1 }} transition={{ duration: reduceMotion ? 0 : 0.28, ease: 'easeOut' }}>
        <BrandMark />
        <span className="startup-name">CryptoGuard <span>AI</span></span>
        <span className="startup-progress" /><p>{message}</p>
      </motion.div>
    </motion.div>}
  </AnimatePresence>
}

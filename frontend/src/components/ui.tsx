import * as Dialog from '@radix-ui/react-dialog'
import * as Select from '@radix-ui/react-select'
import { cva, type VariantProps } from 'class-variance-authority'
import { clsx, type ClassValue } from 'clsx'
import { Check, ChevronDown, ChevronUp, X } from 'lucide-react'
import { createContext, useContext, useEffect, useRef, useState, type ComponentProps, type ReactNode } from 'react'
import { twMerge } from 'tailwind-merge'

// Locally styled shadcn/ui primitives. Radix manages keyboard navigation and dialog focus.
export function cn(...values: ClassValue[]): string {
  return twMerge(clsx(values))
}

const button = cva('button', {
  variants: {
    variant: { primary: 'button-primary', secondary: 'button-secondary', quiet: 'button-quiet' },
    size: { normal: 'button-normal', compact: 'button-compact', icon: 'button-icon' },
  },
  defaultVariants: { variant: 'secondary', size: 'normal' },
})

export function Button({ variant, size, className, type = 'button', ...props }: ComponentProps<'button'> & VariantProps<typeof button>) {
  return <button type={type} className={cn(button({ variant, size }), className)} {...props} />
}

type Choice<T extends string> = { value: T; label: string }

export const WorkspaceActivity = createContext(true)

export function SelectBox<T extends string>({ label, value, choices, change, disabled }: {
  label: string; value: T; choices: Choice<T>[]; change: (value: T) => void; disabled?: boolean
}) {
  const active = useContext(WorkspaceActivity)
  const [open, setOpen] = useState(false)
  useEffect(() => { if (!active) setOpen(false) }, [active])

  return (
    <Select.Root value={value} onValueChange={(next) => change(next as T)} disabled={disabled}
      open={active && open} onOpenChange={setOpen}>
      <Select.Trigger className="select-trigger" aria-label={label}>
        <Select.Value />
        <Select.Icon asChild><ChevronDown size={15} /></Select.Icon>
      </Select.Trigger>
      <Select.Portal>
        <Select.Content className="select-content" position="popper" sideOffset={6}>
          <Select.ScrollUpButton className="select-scroll"><ChevronUp size={15} /></Select.ScrollUpButton>
          <Select.Viewport>
            {choices.map((choice) => (
              <Select.Item key={choice.value} value={choice.value} className="select-item">
                <Select.ItemText>{choice.label}</Select.ItemText>
                <Select.ItemIndicator><Check size={15} /></Select.ItemIndicator>
              </Select.Item>
            ))}
          </Select.Viewport>
          <Select.ScrollDownButton className="select-scroll"><ChevronDown size={15} /></Select.ScrollDownButton>
        </Select.Content>
      </Select.Portal>
    </Select.Root>
  )
}

export function ToggleGroup<T extends string>({ label, value, choices, change, disabled }: {
  label: string; value: T; choices: Choice<T>[]; change: (value: T) => void; disabled?: boolean
}) {
  return (
    <div className="toggle-group" role="group" aria-label={label}>
      {choices.map((choice) => (
        <button key={choice.value} type="button" aria-pressed={value === choice.value} disabled={disabled}
          onClick={() => change(choice.value)}>
          {choice.label}
        </button>
      ))}
    </div>
  )
}

export function Modal({ open, change, title, description, children }: {
  open: boolean; change: (open: boolean) => void; title: string; description: string; children: ReactNode
}) {
  const active = useContext(WorkspaceActivity)
  const opener = useRef<HTMLElement | null>(null)
  useEffect(() => { if (!active && open) change(false) }, [active, change, open])

  return (
    <Dialog.Root open={active && open} onOpenChange={change}>
      <Dialog.Portal>
        <Dialog.Overlay className="modal-overlay" />
        <Dialog.Content className="modal-content" onOpenAutoFocus={() => {
          opener.current = document.activeElement instanceof HTMLElement ? document.activeElement : null
        }} onCloseAutoFocus={(event) => {
          if (!active || opener.current?.closest('[inert]')) event.preventDefault()
          else if (opener.current?.isConnected) { event.preventDefault(); opener.current.focus() }
        }}>
          <header className="modal-header">
            <div>
              <Dialog.Title>{title}</Dialog.Title>
              <Dialog.Description>{description}</Dialog.Description>
            </div>
            <Dialog.Close asChild><Button aria-label="Close dialog" size="icon" variant="quiet"><X size={19} /></Button></Dialog.Close>
          </header>
          {children}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}

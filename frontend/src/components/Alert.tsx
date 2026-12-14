import type { ReactNode } from 'react'

interface AlertProps {
  kind: 'info' | 'warning' | 'error' | 'success'
  title?: string
  children: ReactNode
}

export function Alert({ kind, title, children }: AlertProps) {
  return (
    <div className={`alert alert--${kind}`} role={kind === 'error' ? 'alert' : 'status'}>
      {title ? <strong className="alert__title">{title}</strong> : null}
      <div>{children}</div>
    </div>
  )
}

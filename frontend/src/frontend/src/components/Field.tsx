import type { ReactNode } from 'react'

interface FieldProps {
  id: string
  label: string
  hint?: string
  error?: string
  children: ReactNode
  className?: string
}

/** Rótulo + controle + dica/erro, com associação acessível via `id`. */
export function Field({ id, label, hint, error, children, className }: FieldProps) {
  return (
    <div className={`field${error ? ' field--invalid' : ''}${className ? ` ${className}` : ''}`}>
      <label htmlFor={id}>{label}</label>
      {children}
      {error ? (
        <small className="field__error" id={`${id}-error`} role="alert">
          {error}
        </small>
      ) : hint ? (
        <small className="field__hint" id={`${id}-hint`}>
          {hint}
        </small>
      ) : null}
    </div>
  )
}

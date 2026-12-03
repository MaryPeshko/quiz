import type { Language } from './types'

interface StopConfirmScreenProps {
  language: Language
  onConfirm: () => void
}

export function StopConfirmScreen({ language, onConfirm }: StopConfirmScreenProps) {
  return (
    <section className="screen stop-confirm-screen">
      <h1>{language === 'de' ? 'Challenge stoppen?' : 'Stop challenge?'}</h1>
      <div className="stop-confirm-actions">
        <button onClick={onConfirm}>
          <span>B2</span>{language === 'de' ? 'Ja, stoppen' : 'Yes, stop'}
        </button>
      </div>
    </section>
  )
}

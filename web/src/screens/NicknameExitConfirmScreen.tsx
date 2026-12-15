import type { Language } from './types'

interface NicknameExitConfirmScreenProps {
  language: Language
  onYes: () => void
  onNo: () => void
}

export function NicknameExitConfirmScreen({
  language,
  onYes,
  onNo,
}: NicknameExitConfirmScreenProps) {
  const isGerman = language === 'de'

  return (
    <section className="screen nickname-exit-confirm-screen">
      <h1>{isGerman ? 'Zurück zum Startbildschirm?' : 'Return to start screen?'}</h1>
      <div className="nickname-exit-confirm-actions">
        <button type="button" onClick={onYes}>
          <span>B1</span>{isGerman ? 'Ja' : 'Yes'}
        </button>
        <button type="button" onClick={onNo}>
          <span>B2</span>{isGerman ? 'Nein' : 'No'}
        </button>
      </div>
    </section>
  )
}
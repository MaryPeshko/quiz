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
        <button type="button" className="b1-button" onClick={onYes}>
          {isGerman ? 'Ja' : 'Yes'}
        </button>
        <button type="button" className="b2-button" onClick={onNo}>
          {isGerman ? 'Nein' : 'No'}
        </button>
        <div className="nickname-button-placeholder b3-button-placeholder" aria-hidden="true" />
        <div className="nickname-button-placeholder b4-button-placeholder" aria-hidden="true" />
      </div>
    </section>
  )
}
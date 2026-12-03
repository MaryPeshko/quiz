import type { Language } from './types'

interface PinScreenProps {
  language: Language
  pin: string
  pinDigit: number
  statusMessage: string
  onSelectDigit: (digit: number) => void
  onConfirmDigit: () => void
}

export function PinScreen({
  language,
  pin,
  pinDigit,
  statusMessage,
  onSelectDigit,
  onConfirmDigit,
}: PinScreenProps) {
  return (
    <section className="screen pin-screen">
      <h1>{language === 'de' ? 'Admin-PIN' : 'Admin PIN'}</h1>
      <div className="pin-value">{pin.padEnd(4, '_')}</div>
      <div className="digit-grid">
        {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((digit) => (
          <button
            key={digit}
            className={pinDigit === digit ? 'selected' : ''}
            onClick={() => onSelectDigit(digit)}
          >{digit}</button>
        ))}
      </div>
      <button className="confirm-button" onClick={onConfirmDigit}>
        B1 {language === 'de' ? 'Ziffer bestätigen' : 'Confirm digit'}
      </button>
      {statusMessage && <p className="error">{statusMessage}</p>}
    </section>
  )
}

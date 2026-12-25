import { ASSETS } from '../assets'
import type { Language } from './types'

interface NicknameScreenProps {
  language: Language
  nickname: string
  nicknameError: string
  isValidating: boolean
  letterRow: number
  letterColumn: number
  letterRows: string[]
  onSelectLetter: (rowIndex: number, columnIndex: number) => void
  onAddLetter: () => void
  onStartChallenge: () => void
  onDeleteLetter: () => void
  onReturn: () => void
}

export function NicknameScreen({
  language,
  nickname,
  nicknameError,
  isValidating,
  letterRow,
  letterColumn,
  letterRows,
  onSelectLetter,
  onAddLetter,
  onStartChallenge,
  onDeleteLetter,
  onReturn,
}: NicknameScreenProps) {
  return (
    <section
      className="screen nickname-screen"
      style={{
        backgroundImage:
          `linear-gradient(rgba(8, 38, 54, 0.2), rgba(8, 38, 54, 0.45)),
           url('${ASSETS.startScreen.background}')`,
      }}
    >
      <h1>{language === 'de' ? 'Spitzname' : 'Nickname'}</h1>
      <div className="nickname-value">{nickname || '___'}</div>
      <div className="letter-grid">
        {letterRows.map((row, rowIndex) => (
          <div className="letter-row" key={row}>
            {[...row].map((letter, columnIndex) => (
              <button
                key={`${row}-${letter}`}
                className={letterRow === rowIndex && letterColumn === columnIndex ? 'selected' : ''}
                onClick={() => onSelectLetter(rowIndex, columnIndex)}
                disabled={isValidating}
              >{letter}</button>
            ))}
          </div>
        ))}
      </div>
      <div className="nickname-actions">
        <button className="nickname-button b1-button" onClick={onAddLetter} disabled={isValidating}>{language === 'de' ? 'Buchstabe' : 'Add letter'}</button>
        <button className="nickname-button b2-button" onClick={onStartChallenge} disabled={isValidating}>{isValidating ? (language === 'de' ? 'Prüfen…' : 'Checking…') : 'Start'}</button>
        <button className="nickname-button b3-button" onClick={onDeleteLetter} disabled={isValidating}>{language === 'de' ? 'Löschen' : 'Delete'}</button>
        <button className="nickname-button b4-button" onClick={onReturn} disabled={isValidating}>{language === 'de' ? 'Zurück' : 'Return'}</button>
      </div>
      {nicknameError && <p className="error">{nicknameError}</p>}
    </section>
  )
}

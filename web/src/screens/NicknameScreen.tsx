import type { Language } from './types'

interface NicknameScreenProps {
  language: Language
  nickname: string
  nicknameError: string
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
    <section className="screen nickname-screen">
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
              >{letter}</button>
            ))}
          </div>
        ))}
      </div>
      <div className="nickname-actions">
        <button onClick={onAddLetter}>B1 {language === 'de' ? 'Buchstabe' : 'Add letter'}</button>
        <button onClick={onStartChallenge}>B2 {language === 'de' ? 'Start' : 'Start'}</button>
        <button onClick={onDeleteLetter}>B3 {language === 'de' ? 'Löschen' : 'Delete'}</button>
        <button onClick={onReturn}> {language === 'de' ? 'Zurück' : 'Return'}</button>
      </div>
      {nicknameError && <p className="error">{nicknameError}</p>}
    </section>
  )
}

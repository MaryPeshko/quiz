import type { Language } from './types'

interface AdminScreenProps {
  adminIndex: number
  challengeEnabled: boolean | null
  language: Language
  statusMessage: string
  onSelectAction: (index: number) => void
  onConfirm: () => void
}

export function AdminScreen({
  adminIndex,
  challengeEnabled,
  language,
  statusMessage,
  onSelectAction,
  onConfirm,
}: AdminScreenProps) {
  const labels = [
    challengeEnabled === null
      ? (language === 'de' ? 'Challenge-Status nicht verfügbar' : 'Challenge status unavailable')
      : challengeEnabled
        ? (language === 'de' ? 'Challenge deaktivieren' : 'Disable Challenge')
        : (language === 'de' ? 'Challenge aktivieren' : 'Enable Challenge'),
    language === 'de' ? 'Zurück / Abmelden' : 'Back / Log out',
  ]

  return (
    <section className="screen admin-screen">
      <h1>Admin</h1>
      <p className="admin-availability">
        {language === 'de' ? 'Turnierstatus: ' : 'Tournament status: '}
        <strong>{challengeEnabled === null
          ? (language === 'de' ? 'Unbekannt' : 'Unknown')
          : challengeEnabled
            ? (language === 'de' ? 'Aktiv' : 'Active')
            : (language === 'de' ? 'Inaktiv' : 'Inactive')}</strong>
      </p>
      {labels.map((label, index) => (
        <button
          key={label}
          className={adminIndex === index ? 'selected admin-row' : 'admin-row'}
          disabled={index === 0 && challengeEnabled === null}
          onClick={() => onSelectAction(index)}
        >{label}</button>
      ))}
      <button className="confirm-button" onClick={onConfirm}>
        B1 {language === 'de' ? 'Bestätigen' : 'Confirm'}
      </button>
      {statusMessage && <p className="status">{statusMessage}</p>}
    </section>
  )
}

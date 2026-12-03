interface AdminScreenProps {
  adminIndex: number
  statusMessage: string
  onSelectAction: (index: number) => void
  onConfirm: () => void
}

export function AdminScreen({
  adminIndex,
  statusMessage,
  onSelectAction,
  onConfirm,
}: AdminScreenProps) {
  return (
    <section className="screen admin-screen">
      <h1>Admin</h1>
      {['Start Challenge', 'Stop Challenge', 'Back'].map((label, index) => (
        <button
          key={label}
          className={adminIndex === index ? 'selected admin-row' : 'admin-row'}
          onClick={() => onSelectAction(index)}
        >{label}</button>
      ))}
      <button className="confirm-button" onClick={onConfirm}>B1 Confirm</button>
      {statusMessage && <p className="status">{statusMessage}</p>}
    </section>
  )
}

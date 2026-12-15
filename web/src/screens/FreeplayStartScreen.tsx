interface FreeplayStartScreenProps {
  onStart: () => void
}

export function FreeplayStartScreen({ onStart }: FreeplayStartScreenProps) {
  return (
    <section className="screen freeplay-start-screen">
      <button type="button" className="freeplay-start-button" onClick={onStart}>
        <span>B1</span>Start
      </button>
    </section>
  )
}
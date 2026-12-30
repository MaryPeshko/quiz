export function LeaderboardScreen({ language, onBackToStart }: {
  language: 'en' | 'de'
  records: unknown[]
  onBackToStart: () => void
}) {
  return (
    <section
      className="screen leaderboard-screen"
      style={{
        backgroundImage: "url('/assets/startscreen/background/startscreen_background.png')",
        backgroundPosition: 'center',
        backgroundRepeat: 'no-repeat',
        backgroundSize: 'cover',
      }}
    >
      <h1 style={{ color: 'white', lineHeight: 2 }}>
        The challenge is over.<br />
        See the leaderboard:<br />
        https://marypeshko.github.io/
      </h1>
      <div className="leaderboard-actions">
        <button type="button" className="leaderboard-back-button b1-button" onClick={onBackToStart}>
          {language === 'de' ? 'Zum Start' : 'Back to start'}
        </button>
        <div className="leaderboard-button-placeholder b2-button-placeholder" aria-hidden="true" />
        <div className="leaderboard-button-placeholder b3-button-placeholder" aria-hidden="true" />
        <div className="leaderboard-button-placeholder b4-button-placeholder" aria-hidden="true" />
      </div>
    </section>
  )
}

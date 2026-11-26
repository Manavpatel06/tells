import { useRef } from 'react'
import { displayName, formatOperatorShare, formatTiming, habitSentence, siteRate, sortHabits, sortOperatorPlayers } from '../data/format'
import type { Habit, OperatorPlayer, Side, SideSummary, SiteRoundType, View } from '../data/types'
import { habitId } from '../map/BoardMap'

interface BoardRailProps {
  summary: SideSummary
  side: Side
  view: View
  selectedHabit: string | null
  hoveredHabit: string | null
  onViewChange: (view: View) => void
  onSelectHabit: (id: string | null) => void
  onHoverHabit: (id: string | null) => void
}

const views: Array<{ id: View; label: string }> = [
  { id: 'utility', label: 'Utility' },
  { id: 'operator', label: 'Operator' },
  { id: 'sites', label: 'Sites' },
]

export function BoardRail({
  summary,
  side,
  view,
  selectedHabit,
  hoveredHabit,
  onViewChange,
  onSelectHabit,
  onHoverHabit,
}: BoardRailProps) {
  const habits = sortHabits(summary.habits)
  const selectedIndex = habits.findIndex((habit, index) => habitId(habit, index) === selectedHabit)
  const selected = selectedIndex >= 0 ? habits[selectedIndex] : null

  return (
    <aside className="rail" aria-label="Scouting summaries">
      <nav className="view-tabs" aria-label="Scouting view">
        {views.map(item => (
          <button
            className="view-tab"
            key={item.id}
            type="button"
            aria-pressed={view === item.id}
            onClick={() => onViewChange(item.id)}
          >
            {item.label}
          </button>
        ))}
      </nav>
      {view === 'utility' && (
        <UtilityPanel
          habits={habits}
          selectedHabit={selectedHabit}
          hoveredHabit={hoveredHabit}
          onSelectHabit={onSelectHabit}
          onHoverHabit={onHoverHabit}
        />
      )}
      {view === 'operator' && <OperatorPanel players={summary.operator.players} />}
      {view === 'sites' && <SitesPanel siteHits={summary.site_hits} />}
      {selected && view === 'utility' && (
        <HabitDetail habit={selected} side={side} onClose={() => onSelectHabit(null)} />
      )}
    </aside>
  )
}

interface UtilityPanelProps {
  habits: Habit[]
  selectedHabit: string | null
  hoveredHabit: string | null
  onSelectHabit: (id: string | null) => void
  onHoverHabit: (id: string | null) => void
}

function UtilityPanel({ habits, selectedHabit, hoveredHabit, onSelectHabit, onHoverHabit }: UtilityPanelProps) {
  const rowRefs = useRef<Array<HTMLButtonElement | null>>([])

  return (
    <section className="rail-panel" aria-labelledby="utility-heading">
      <div className="rail-heading">
        <h2 id="utility-heading">Utility habits</h2>
        <span>{habits.length} habits</span>
      </div>
      {habits.length ? (
        <ol className="habit-list">
          {habits.map((habit, index) => {
            const id = habitId(habit, index)
            const highlighted = id === selectedHabit || id === hoveredHabit
            return (
              <li key={id}>
                <button
                  ref={element => { rowRefs.current[index] = element }}
                  type="button"
                  className={`habit-row${highlighted ? ' is-highlighted' : ''}${habit.occasional ? ' is-occasional' : ''}`}
                  aria-pressed={id === selectedHabit}
                  onMouseEnter={() => onHoverHabit(id)}
                  onMouseLeave={() => onHoverHabit(null)}
                  onFocus={() => onHoverHabit(id)}
                  onBlur={() => onHoverHabit(null)}
                  onClick={() => onSelectHabit(id === selectedHabit ? null : id)}
                  onKeyDown={event => {
                    if (event.key !== 'ArrowDown' && event.key !== 'ArrowUp') return
                    event.preventDefault()
                    const direction = event.key === 'ArrowDown' ? 1 : -1
                    const nextIndex = (index + direction + habits.length) % habits.length
                    rowRefs.current[nextIndex]?.focus()
                    onSelectHabit(habitId(habits[nextIndex], nextIndex))
                  }}
                >
                  <span className="rank-number">{index + 1}</span>
                  <span className="habit-copy">
                    <span className="habit-title"><strong>{displayName(habit.agent)}</strong><span>{displayName(habit.ability)}</span></span>
                    <span className="frequency-line"><span>{habit.rounds} of {habit.n} rounds</span><span>{Math.round(habit.percentage)}%</span></span>
                    <span className="frequency-track" aria-hidden="true">
                      <span className="frequency-fill" style={{ width: `${Math.min(100, Math.max(0, habit.percentage))}%` }} />
                      <span className="frequency-interval" style={{ left: `${habit.wilson_90[0]}%`, width: `${Math.max(0, habit.wilson_90[1] - habit.wilson_90[0])}%` }} />
                    </span>
                    <span className="timing-line">{formatTiming(habit)}</span>
                    {habit.n < 8 && <span className="sample-flag">Thin sample · n={habit.n}</span>}
                    {habit.occasional && <span className="sample-flag">Occasional</span>}
                  </span>
                </button>
              </li>
            )
          })}
        </ol>
      ) : <p className="empty-panel">No utility habits recorded for this side.</p>}
    </section>
  )
}

function HabitDetail({ habit, side, onClose }: { habit: Habit; side: Side; onClose: () => void }) {
  return (
    <section className="detail-drawer" aria-labelledby="detail-heading">
      <div className="detail-heading">
        <div>
          <p className="detail-kicker">Habit detail</p>
          <h2 id="detail-heading">{displayName(habit.agent)} · {displayName(habit.ability)}</h2>
        </div>
        <button className="close-button" type="button" aria-label="Close habit details" onClick={onClose}>×</button>
      </div>
      <p className="detail-sentence">{habitSentence(habit, side)}</p>
      <p className="detail-interval">90% Wilson range: {habit.wilson_90[0]}–{habit.wilson_90[1]}% · {habit.rounds} of {habit.n} rounds</p>
      <p className="detail-cast-label">Cast by</p>
      <ul className="cast-list">
        {habit.players.map(player => <li key={player.name}><span>{player.name}</span><span>{player.casts} casts</span></li>)}
      </ul>
    </section>
  )
}

function OperatorPanel({ players }: { players: OperatorPlayer[] }) {
  const sortedPlayers = sortOperatorPlayers(players)
  return (
    <section className="rail-panel" aria-labelledby="operator-heading">
      <div className="rail-heading">
        <h2 id="operator-heading">Operator profile</h2>
        <span>{sortedPlayers.reduce((sum, player) => sum + player.kills, 0)} kills</span>
      </div>
      {sortedPlayers.length ? (
        <ol className="operator-list">
          {sortedPlayers.map((player, index) => (
            <li className="operator-row" key={player.name}>
              <span className="rank-number">{index + 1}</span>
              <div className="operator-copy">
                <strong>{player.name}</strong>
                <span>{player.kills} Op kills · {player.first_kills} first kills</span>
                <span className="operator-share">{formatOperatorShare(player)}</span>
                {player.thin_sample && <span className="sample-flag">Thin sample · n={player.operator_kills_n}</span>}
              </div>
            </li>
          ))}
        </ol>
      ) : <p className="empty-panel">No Op kills recorded on this side.</p>}
      <p className="rail-note">Spots on the map require at least three kills.</p>
    </section>
  )
}

const roundOrder = ['pistol', 'eco', 'half', 'full', 'unknown']

function SitesPanel({ siteHits }: { siteHits: SiteRoundType[] }) {
  const sorted = [...siteHits].sort((left, right) => {
    const leftIndex = roundOrder.indexOf(left.round_type)
    const rightIndex = roundOrder.indexOf(right.round_type)
    return (leftIndex < 0 ? roundOrder.length : leftIndex) - (rightIndex < 0 ? roundOrder.length : rightIndex)
  })

  return (
    <section className="rail-panel" aria-labelledby="sites-heading">
      <div className="rail-heading">
        <h2 id="sites-heading">Site hits</h2>
        <span>Attack rounds</span>
      </div>
      {sorted.length ? sorted.map(category => (
        <section className="round-type" key={category.round_type}>
          <div className="round-type-heading">
            <h3>{category.round_type === 'half' ? 'Half buy' : category.round_type === 'unknown' ? 'Other' : titleCase(category.round_type)}</h3>
            <span>{category.rounds} rounds · {category.planted} planted · {category.no_plant} no plant</span>
          </div>
          {category.sites.length ? (
            <ul className="site-list">
              {category.sites.map(site => (
                <li className="site-row" key={site.site}>
                  <span>{site.site}</span>
                  <span>{siteRate(site).count} of {siteRate(site).n} attacks · {Math.round(site.percentage)}%</span>
                  {site.thin_sample && <span className="sample-flag">Thin sample · n={site.n}</span>}
                  {site.median_plant_time !== null && <span className="timing-line">Median plant {site.median_plant_time.toFixed(1)} s</span>}
                </li>
              ))}
            </ul>
          ) : <p className="empty-panel">No plants recorded.</p>}
        </section>
      )) : <p className="empty-panel">No site hits recorded.</p>}
    </section>
  )
}

function titleCase(value: string): string {
  return value.charAt(0).toUpperCase() + value.slice(1)
}
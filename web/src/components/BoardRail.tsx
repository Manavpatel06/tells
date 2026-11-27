import { useEffect, useRef, useState } from 'react'
import { countLabel, displayName, formatOperatorShare, formatTiming, siteRate, sortOperatorPlayers } from '../data/format'
import { formatHabitFrequency, habitRoundRate, habitSentenceForFilter, habitsForFilter } from '../data/rounds'
import type { AllMapOperatorPlayer, AllMapOperatorSide, Habit, OperatorPlayer, RoundFilter, RoundType, Side, SideSummary, SiteRoundType, View } from '../data/types'
import { habitId } from '../map/BoardMap'

interface BoardRailProps {
  summary: SideSummary
  side: Side
  allMapOperator: AllMapOperatorSide
  allMapCoverage: { games: number; maps: number }
  mapTotalOperatorKills: number
  scopeKey: string
  view: View
  roundFilter: RoundFilter
  selectedHabit: string | null
  detailOpen: boolean
  hoveredHabit: string | null
  onViewChange: (view: View) => void
  onSelectHabit: (id: string | null) => void
  onOpenHabit: (id: string) => void
  onCloseHabitDetail: () => void
  onHoverHabit: (id: string | null) => void
}

const views: Array<{ id: View; label: string }> = [
  { id: 'utility', label: 'Utility' },
  { id: 'operator', label: 'Operator' },
  { id: 'sites', label: 'Sites' },
]
const habitRoundTypes: Array<{ id: RoundType; label: string }> = [
  { id: 'pistol', label: 'pistol' },
  { id: 'eco', label: 'eco round' },
  { id: 'half', label: 'half buy' },
  { id: 'full', label: 'full buy' },
]

function hasMapCounts(player: OperatorPlayer): player is AllMapOperatorPlayer {
  return 'map_counts' in player && Array.isArray(player.map_counts)
}

export function BoardRail({
  summary,
  side,
  allMapOperator,
  allMapCoverage,
  mapTotalOperatorKills,
  scopeKey,
  view,
  roundFilter,
  selectedHabit,
  detailOpen,
  hoveredHabit,
  onViewChange,
  onSelectHabit,
  onOpenHabit,
  onCloseHabitDetail,
  onHoverHabit,
}: BoardRailProps) {
  const habits = habitsForFilter(summary.habits, summary.pistol_habits ?? [], roundFilter)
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
      {view === 'utility' && selected && detailOpen ? (
        <HabitDetail habit={selected} side={side} roundFilter={roundFilter} onBack={onCloseHabitDetail} />
      ) : view === 'utility' && (
        <UtilityPanel
          habits={habits}
          side={side}
          roundFilter={roundFilter}
          selectedHabit={selectedHabit}
          hoveredHabit={hoveredHabit}
          onSelectHabit={onSelectHabit}
          onOpenHabit={onOpenHabit}
          onHoverHabit={onHoverHabit}
        />
      )}
      {view === 'operator' && (
        <OperatorPanel
          mapPlayers={summary.operator.players}
          allMapOperator={allMapOperator}
          allMapCoverage={allMapCoverage}
          mapTotalOperatorKills={mapTotalOperatorKills}
          scopeKey={scopeKey}
        />
      )}
      {view === 'sites' && <SitesPanel siteHits={summary.site_hits} side={side} />}
    </aside>
  )
}

interface UtilityPanelProps {
  habits: Habit[]
  side: Side
  roundFilter: RoundFilter
  selectedHabit: string | null
  hoveredHabit: string | null
  onSelectHabit: (id: string | null) => void
  onOpenHabit: (id: string) => void
  onHoverHabit: (id: string | null) => void
}

function UtilityPanel({ habits, side, roundFilter, selectedHabit, hoveredHabit, onSelectHabit, onOpenHabit, onHoverHabit }: UtilityPanelProps) {
  const rowRefs = useRef<Array<HTMLButtonElement | null>>([])

  useEffect(() => {
    if (!selectedHabit) return
    const selectedIndex = habits.findIndex((habit, index) => habitId(habit, index) === selectedHabit)
    const row = rowRefs.current[selectedIndex]
    if (!row) return
    row.scrollIntoView({ block: 'nearest' })
    row.focus({ preventScroll: true })
  }, [roundFilter, selectedHabit])

  return (
    <section className="rail-panel" aria-labelledby="utility-heading">
      <div className="rail-heading">
        <h2 id="utility-heading">Utility habits</h2>
        <span>{countLabel(habits.length, 'habit')}</span>
      </div>
      {habits.length ? (
        <ol className="habit-list">
          {habits.map((habit, index) => {
            const id = habitId(habit, index)
            const highlighted = id === selectedHabit || id === hoveredHabit
            const rate = habitRoundRate(habit, roundFilter)
            const occasional = rate.n > 0 && rate.k / rate.n < 0.2
            return (
              <li key={id}>
                <button
                  ref={element => { rowRefs.current[index] = element }}
                  type="button"
                  className={`habit-row${highlighted ? ' is-highlighted' : ''}${occasional ? ' is-occasional' : ''}`}
                  aria-pressed={id === selectedHabit}
                  onMouseEnter={() => onHoverHabit(id)}
                  onMouseLeave={() => onHoverHabit(null)}
                  onFocus={() => onHoverHabit(id)}
                  onBlur={() => onHoverHabit(null)}
                  onClick={() => onOpenHabit(id)}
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
                    <span className="frequency-line">{formatHabitFrequency(habit, side, roundFilter)}</span>
                    <span className="frequency-track" aria-hidden="true">
                      <span className="frequency-fill" style={{ width: `${Math.min(100, Math.max(0, rate.percentage))}%` }} />
                      <span className="frequency-interval" style={{ left: `${rate.wilson_90[0]}%`, width: `${Math.max(0, rate.wilson_90[1] - rate.wilson_90[0])}%` }} />
                    </span>
                    <span className="timing-line">{formatTiming(habit)}</span>
                    {rate.thin_sample && <span className="sample-flag">Thin sample, n={rate.n}</span>}
                    {occasional && <span className="sample-flag">Occasional</span>}
                  </span>
                </button>
              </li>
            )
          })}
        </ol>
      ) : <p className="empty-panel">No {roundFilter === 'all' ? 'utility' : `${roundFilter} utility`} habits recorded for this side.</p>}
    </section>
  )
}

function HabitDetail({ habit, side, roundFilter, onBack }: { habit: Habit; side: Side; roundFilter: RoundFilter; onBack: () => void }) {
  const rate = habitRoundRate(habit, roundFilter)
  const roundCounts = habitRoundTypes.map(roundType => {
    const count = habit.round_type_counts?.[roundType.id]
    if (!count) return null
    return {
      id: roundType.id,
      label: roundType.label,
      value: `${count.k} of ${countLabel(count.n, `${side} ${roundType.label}`)}, ${Math.round(count.percentage)}%`,
    }
  }).filter((item): item is NonNullable<typeof item> => item !== null)
  return (
    <section className="detail-drawer" aria-labelledby="detail-heading">
      <button className="plain-button detail-back" type="button" onClick={onBack}>Back to habits</button>
      <div className="detail-heading">
        <div>
          <p className="detail-kicker">Habit detail</p>
          <h2 id="detail-heading">{displayName(habit.agent)}, {displayName(habit.ability)}</h2>
        </div>
      </div>
      <p className="detail-sentence">{habitSentenceForFilter(habit, side, roundFilter)}</p>
      <p className="detail-interval">90% Wilson range: {rate.wilson_90[0].toFixed(1)}–{rate.wilson_90[1].toFixed(1)}%, {formatHabitFrequency(habit, side, roundFilter)}</p>
      <p className="detail-timing">{formatTiming(habit)}</p>
      <p className="detail-cast-label">Cast by</p>
      <ul className="cast-list">
        {habit.players.map(player => <li key={player.name}><span>{player.name}</span><span>{countLabel(player.casts, 'cast')}</span></li>)}
      </ul>
      {roundCounts.length > 0 && <>
        <p className="detail-cast-label">By round type</p>
        <ul className="cast-list detail-round-counts">
          {roundCounts.map(item => <li key={item.id}><span>{item.label}</span><span>{item.value}</span></li>)}
        </ul>
      </>}
    </section>
  )
}

function OperatorPanel({
  mapPlayers,
  allMapOperator,
  allMapCoverage,
  mapTotalOperatorKills,
  scopeKey,
}: {
  mapPlayers: OperatorPlayer[]
  allMapOperator: AllMapOperatorSide
  allMapCoverage: { games: number; maps: number }
  mapTotalOperatorKills: number
  scopeKey: string
}) {
  const [selectedScope, setSelectedScope] = useState<{ key: string; scope: 'map' | 'all' } | null>(null)
  const defaultScope = mapTotalOperatorKills < 8 ? 'all' : 'map'
  const scope = selectedScope?.key === scopeKey ? selectedScope.scope : defaultScope
  const profile = scope === 'all' ? allMapOperator : null
  const sortedPlayers = sortOperatorPlayers(profile?.players ?? mapPlayers)
  const totalKills = profile?.kills ?? mapPlayers.reduce((sum, player) => sum + player.kills, 0)
  return (
    <section className="rail-panel" aria-labelledby="operator-heading">
      <div className="rail-heading">
        <h2 id="operator-heading">Operator profile</h2>
        <span>{countLabel(totalKills, 'Op kill')}</span>
      </div>
      <div className="operator-scope" role="group" aria-label="Operator scope">
        <button type="button" aria-pressed={scope === 'map'} onClick={() => setSelectedScope({ key: scopeKey, scope: 'map' })}>This map</button>
        <button type="button" aria-pressed={scope === 'all'} onClick={() => setSelectedScope({ key: scopeKey, scope: 'all' })}>All maps</button>
      </div>
      {sortedPlayers.length ? (
        <ol className="operator-list">
          {sortedPlayers.map((player, index) => (
            <li className="operator-row" key={player.name}>
              <span className="rank-number">{index + 1}</span>
              <div className="operator-copy">
                <strong>{player.name}</strong>
                <span>{countLabel(player.kills, 'Op kill')}, {countLabel(player.first_kills, 'first kill')}</span>
                <span className="operator-share">{formatOperatorShare(player)}</span>
                {player.thin_sample && <span className="sample-flag">Thin sample, n={player.operator_kills_n}</span>}
                {scope === 'all' && hasMapCounts(player) && player.map_counts.length > 0 && (
                  <span className="operator-maps">
                    {player.map_counts.map(item => `${displayName(item.name)}: ${countLabel(item.kills, 'Op kill')}, ${countLabel(item.first_kills, 'first kill')}`).join('; ')}
                  </span>
                )}
              </div>
            </li>
          ))}
        </ol>
      ) : <p className="empty-panel">No Op kills recorded on this side.</p>}
      <p className="rail-note">{scope === 'all' ? `Across ${allMapCoverage.games} games on ${allMapCoverage.maps} maps.` : 'Spots on the map require at least three kills.'}</p>
    </section>
  )
}

const roundOrder = ['pistol', 'eco', 'half', 'full', 'unknown']

function SitesPanel({ siteHits, side }: { siteHits: SiteRoundType[]; side: Side }) {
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
      {side === 'defense' ? <p className="empty-panel">Site hits are measured on attack.</p> : sorted.length ? sorted.map(category => (
        <section className="round-type" key={category.round_type}>
          <div className="round-type-heading">
            <h3>{category.round_type === 'half' ? 'Half buy' : category.round_type === 'unknown' ? 'Other' : titleCase(category.round_type)}</h3>
            <span>{countLabel(category.rounds, 'round')}, {countLabel(category.planted, 'plant')}, {countLabel(category.no_plant, 'round without a plant')}</span>
          </div>
          {category.sites.length ? (
            <ul className="site-list">
              {category.sites.map(site => (
                <li className="site-row" key={site.site}>
                  <span>{site.site}</span>
                  <span>{siteRate(site).count} of {countLabel(siteRate(site).n, 'attack')}, {Math.round(site.percentage)}%</span>
                  {site.thin_sample && <span className="sample-flag">Thin sample, n={site.n}</span>}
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
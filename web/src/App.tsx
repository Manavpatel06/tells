import { useCallback, useEffect, useState } from 'react'
import { BoardRail } from './components/BoardRail'
import { loadIndex, loadMap, loadTeamAll, loadTeamMap } from './data/loader'
import type { DataIndex, MatchupData, Side, TeamIndexEntry, View } from './data/types'
import { countLabel, displayName, sortHabits } from './data/format'
import { BoardMap } from './map/BoardMap'

interface Selection {
  teamSlug: string
  mapSlug: string
  side: Side
  view: View
}

const validViews: View[] = ['utility', 'operator', 'sites']

function readSelection(): Selection {
  const query = new URLSearchParams(window.location.search)
  const side = query.get('side') === 'defense' ? 'defense' : 'attack'
  const rawView = query.get('view') as View | null
  return {
    teamSlug: query.get('team') || 'cloud9',
    mapSlug: query.get('map') || '',
    side,
    view: rawView && validViews.includes(rawView) ? rawView : 'utility',
  }
}

function selectionUrl(selection: Selection, includeView = true): string {
  const query = new URLSearchParams({ team: selection.teamSlug, map: selection.mapSlug })
  if (includeView) {
    query.set('side', selection.side)
    query.set('view', selection.view)
  }
  return `${window.location.pathname}?${query.toString()}`
}

function mapDisplayName(index: DataIndex | null, slug: string): string {
  return displayName(index?.maps.find(map => map.slug === slug)?.name ?? slug)
}

function dateLabel(index: DataIndex | null): string {
  const start = index?.data_date_range.start
  const end = index?.data_date_range.end
  if (!start || !end) return ''
  const first = new Date(start)
  const last = new Date(end)
  if (Number.isNaN(first.valueOf()) || Number.isNaN(last.valueOf())) return ''
  const firstMonth = first.toLocaleString('en-US', { month: 'short' })
  const lastMonth = last.toLocaleString('en-US', { month: 'short' })
  const firstYear = first.getUTCFullYear()
  const lastYear = last.getUTCFullYear()
  if (firstYear === lastYear && firstMonth === lastMonth) return `${firstMonth} ${firstYear}`
  if (firstYear === lastYear) return `${firstMonth}–${lastMonth} ${firstYear}`
  return `${firstMonth} ${firstYear}–${lastMonth} ${lastYear}`
}

function highestGameMap(team: TeamIndexEntry): string {
  return [...team.maps].sort((left, right) => right.games - left.games || left.name.localeCompare(right.name))[0]?.slug ?? ''
}

export function App() {
  const [index, setIndex] = useState<DataIndex | null>(null)
  const [selection, setSelection] = useState(readSelection)
  const [resolved, setResolved] = useState(false)
  const [matchup, setMatchup] = useState<MatchupData | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [missingMap, setMissingMap] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedHabit, setSelectedHabit] = useState<string | null>(null)
  const [hoveredHabit, setHoveredHabit] = useState<string | null>(null)
  const [teamMenuOpen, setTeamMenuOpen] = useState(false)
  const [teamQuery, setTeamQuery] = useState('')
  const [route, setRoute] = useState(window.location.pathname)

  useEffect(() => {
    let active = true
    loadIndex()
      .then(data => {
        if (active) setIndex(data)
      })
      .catch(() => {
        if (active) setError('Scouting data could not be loaded. Check the connection and try again.')
      })
    return () => { active = false }
  }, [])

  useEffect(() => {
    if (!index || resolved) return
    setSelection(current => {
      const team = index.teams.find(item => item.slug === current.teamSlug)
        ?? index.teams.find(item => item.slug === 'cloud9')
        ?? index.teams[0]
      if (!team) return current
      return {
        ...current,
        teamSlug: team.slug,
        mapSlug: current.mapSlug || highestGameMap(team),
      }
    })
    setResolved(true)
  }, [index, resolved])

  useEffect(() => {
    if (!resolved || !selection.mapSlug) return
    const url = selectionUrl(selection, route !== '/sheet')
    if (`${window.location.pathname}${window.location.search}` !== url) {
      window.history.replaceState(null, '', url)
    }
  }, [resolved, route, selection])

  useEffect(() => {
    const handlePopState = () => {
      setSelection(readSelection())
      setRoute(window.location.pathname)
      setSelectedHabit(null)
    }
    window.addEventListener('popstate', handlePopState)
    return () => window.removeEventListener('popstate', handlePopState)
  }, [])

  useEffect(() => {
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key !== 'Escape') return
      setSelectedHabit(null)
      setHoveredHabit(null)
      setTeamMenuOpen(false)
    }
    window.addEventListener('keydown', handleEscape)
    return () => window.removeEventListener('keydown', handleEscape)
  }, [])

  const team = index?.teams.find(item => item.slug === selection.teamSlug) ?? null
  const mapEntry = team?.maps.find(item => item.slug === selection.mapSlug) ?? null
  const teamMapAvailable = Boolean(mapEntry)

  const loadMatchup = useCallback(() => {
    if (!index || !resolved || !team || !selection.mapSlug) return
    let active = true
    setIsLoading(true)
    setMissingMap(false)
    setError(null)
    setMatchup(null)
    setSelectedHabit(null)
    if (!team.maps.some(item => item.slug === selection.mapSlug)) {
      setMissingMap(true)
      setIsLoading(false)
      return () => { active = false }
    }
    Promise.all([
      loadMap(selection.mapSlug),
      loadTeamMap(team.slug, selection.mapSlug),
      loadTeamAll(team.slug),
    ])
      .then(([map, teamMap, allMaps]) => {
        if (active) setMatchup({ index, map, teamMap, allMaps })
      })
      .catch(() => {
        if (active) setError('Scouting data could not be loaded. Check the connection and try again.')
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => { active = false }
  }, [index, resolved, selection.mapSlug, team])

  useEffect(() => loadMatchup(), [loadMatchup])

  const updateSelection = (next: Selection) => {
    setSelection(next)
    setSelectedHabit(null)
    setHoveredHabit(null)
    window.history.pushState(null, '', selectionUrl(next, route !== '/sheet'))
  }

  const changeTeam = (nextTeam: TeamIndexEntry) => {
    const next = { ...selection, teamSlug: nextTeam.slug, mapSlug: highestGameMap(nextTeam) }
    updateSelection(next)
    setTeamMenuOpen(false)
    setTeamQuery('')
  }

  const changeSide = (side: Side) => updateSelection({ ...selection, side })
  const changeView = (view: View) => updateSelection({ ...selection, view })

  const goToSheet = () => {
    window.history.pushState(null, '', `/sheet?${new URLSearchParams({ team: selection.teamSlug, map: selection.mapSlug })}`)
    setRoute('/sheet')
    setSelectedHabit(null)
  }

  const goToBoard = () => {
    const query = new URLSearchParams({
      team: selection.teamSlug,
      map: selection.mapSlug,
      side: selection.side,
      view: selection.view,
    })
    window.history.pushState(null, '', `/?${query.toString()}`)
    setRoute('/')
  }

  const currentMapName = mapDisplayName(index, selection.mapSlug)
  const header = (
    <header className="page-header">
      <div className="title-block">
        <div className="team-picker-wrap">
          <button
            className="team-title"
            type="button"
            aria-expanded={teamMenuOpen}
            aria-haspopup="listbox"
            onClick={() => setTeamMenuOpen(open => !open)}
          >
            {team?.name ?? 'Tells'} <span className="picker-chevron" aria-hidden="true" />
          </button>
          {teamMenuOpen && index && (
            <div className="team-picker">
              <label className="visually-hidden" htmlFor="team-search">Search teams</label>
              <input
                id="team-search"
                type="search"
                placeholder="Search teams"
                value={teamQuery}
                onChange={event => setTeamQuery(event.target.value)}
                autoFocus
              />
              <div className="team-options" role="listbox" aria-label="Teams">
                {index.teams
                  .filter(item => item.name.toLocaleLowerCase().includes(teamQuery.toLocaleLowerCase()))
                  .map(item => (
                    <button
                      key={item.slug}
                      type="button"
                      role="option"
                      aria-selected={item.slug === team?.slug}
                      onClick={() => changeTeam(item)}
                    >
                      <span>{item.name}</span><span>{countLabel(item.maps.length, 'map')}</span>
                    </button>
                  ))}
                {!index.teams.some(item => item.name.toLocaleLowerCase().includes(teamQuery.toLocaleLowerCase())) && (
                  <p className="empty-panel">No teams found.</p>
                )}
              </div>
            </div>
          )}
        </div>
        <p className="match-meta">
          {mapEntry ? `${countLabel(mapEntry.games, 'game')} on ${displayName(mapEntry.name)}` : `No games on ${currentMapName}`}<span>{dateLabel(index)}</span>
        </p>
      </div>
      <div className="header-controls">
        <label className="map-control">
          <span className="visually-hidden">Map</span>
          <select
            aria-label="Map"
            value={selection.mapSlug}
            onChange={event => updateSelection({ ...selection, mapSlug: event.target.value })}
          >
            {!teamMapAvailable && selection.mapSlug && <option value={selection.mapSlug}>{currentMapName}</option>}
            {(team?.maps ?? []).map(item => <option value={item.slug} key={item.slug}>{displayName(item.name)}</option>)}
          </select>
        </label>
        <div className="side-control" role="group" aria-label="Side">
          <button type="button" aria-pressed={selection.side === 'attack'} onClick={() => changeSide('attack')}>Attack</button>
          <button type="button" aria-pressed={selection.side === 'defense'} onClick={() => changeSide('defense')}>Defense</button>
        </div>
        {route === '/sheet' ? (
          <button className="print-button" type="button" onClick={() => window.print()}>Print</button>
        ) : (
          <button className="print-button" type="button" onClick={goToSheet}>Print sheet</button>
        )}
      </div>
    </header>
  )
  const sheetToolbar = (
    <div className="sheet-toolbar">
      <button className="plain-button" type="button" onClick={goToBoard}>Back to board</button>
      <button className="print-button" type="button" onClick={() => window.print()}>Print</button>
    </div>
  )

  if (error) {
    return <main className="app-shell">{route === '/sheet' ? sheetToolbar : header}<section className="state-panel"><p>{error}</p><button className="plain-button" type="button" onClick={() => window.location.reload()}>Try again</button></section></main>
  }

  if (!index || !resolved || isLoading) {
    return <main className="app-shell">{route === '/sheet' ? sheetToolbar : header}<p className="loading-state" role="status">Loading scouting data…</p></main>
  }

  if (missingMap || !matchup) {
    const emptyText = `No games on ${currentMapName} for ${team?.name ?? selection.teamSlug} in this data. Pick another map.`
    if (route === '/sheet') return <main className="app-shell sheet-page">{sheetToolbar}<section className="state-panel"><p>{emptyText}</p></section></main>
    return <main className="app-shell">{header}<section className="state-panel" role="status"><p>{emptyText}</p></section><Footer /></main>
  }

  if (route === '/sheet') {
    return (
      <main className="app-shell sheet-page">
        {sheetToolbar}
        <PrintSheet data={matchup} />
        <Footer />
      </main>
    )
  }

  const summary = matchup.teamMap.sides[selection.side]
  const habits = sortHabits(summary.habits)

  return (
    <main className={`app-shell side-${selection.side}`}>
      {header}
      <section className="board-layout" aria-label={`${team?.name} on ${matchup.map.name}`}>
        <div className="map-column">
          <BoardMap
            map={matchup.map}
            side={selection.side}
            view={selection.view}
            habits={habits}
            operatorSpots={summary.operator.spots}
            selectedHabit={selectedHabit}
            hoveredHabit={hoveredHabit}
            onSelectHabit={setSelectedHabit}
            onHoverHabit={setHoveredHabit}
          />
        </div>
        <BoardRail
          summary={summary}
          side={selection.side}
          allMapOperator={matchup.allMaps.sides[selection.side]}
          mapTotalOperatorKills={
            matchup.teamMap.sides.attack.operator.kills
            + matchup.teamMap.sides.defense.operator.kills
          }
          mapName={displayName(matchup.map.name)}
          scopeKey={`${selection.teamSlug}:${selection.mapSlug}`}
          view={selection.view}
          selectedHabit={selectedHabit}
          hoveredHabit={hoveredHabit}
          onViewChange={changeView}
          onSelectHabit={setSelectedHabit}
          onHoverHabit={setHoveredHabit}
        />
      </section>
      <Footer />
    </main>
  )
}

function PrintSheet({ data }: { data: MatchupData }) {
  return (
    <article className="print-sheet">
      <div className="sheet-heading">
        <h1>{data.teamMap.team.name}</h1>
        <p>{displayName(data.map.name)} scouting sheet, {countLabel(data.teamMap.games, 'game')}</p>
      </div>
      <div className="sheet-sides">
        <SheetSide data={data} side="attack" />
        <SheetSide data={data} side="defense" />
      </div>
    </article>
  )
}

function SheetSide({ data, side }: { data: MatchupData; side: Side }) {
  const summary = data.teamMap.sides[side]
  const habits = sortHabits(summary.habits).slice(0, 5)
  const roundTypeOrder = ['pistol', 'eco', 'half', 'full']
  const siteCategories = [...summary.site_hits]
    .sort((left, right) => roundTypeOrder.indexOf(left.round_type) - roundTypeOrder.indexOf(right.round_type))
    .filter(category => ['pistol', 'eco', 'half', 'full'].includes(category.round_type))
  return (
    <section className={`sheet-side sheet-${side}`}>
      <h2>{side === 'attack' ? 'Attack' : 'Defense'}</h2>
      <div className="sheet-map">
        <BoardMap
          map={data.map}
          side={side}
          view="utility"
          habits={habits}
          operatorSpots={summary.operator.spots}
          selectedHabit={null}
          hoveredHabit={null}
          onSelectHabit={() => undefined}
          onHoverHabit={() => undefined}
        />
      </div>
      <h3>Top habits</h3>
      {habits.length ? <table className="sheet-table">
        <thead><tr><th>Agent and ability</th><th>Rounds</th><th>Timing</th></tr></thead>
        <tbody>{habits.map((habit, index) => <tr key={`${habit.agent}-${habit.ability}-${index}`}>
          <td>{displayName(habit.agent)}, {displayName(habit.ability)}</td>
          <td>{habit.rounds} of {habit.n} ({Math.round(habit.percentage)}%)</td>
          <td>{habit.timing.median.toFixed(1)} s median</td>
        </tr>)}</tbody>
      </table> : <p>No utility habits recorded.</p>}
      <h3>Operator</h3>
      {summary.operator.players.length ? <ul className="sheet-players">
        {summary.operator.players.slice(0, 5).map(player => (
          <li key={player.name}>
            <strong>{player.name}</strong>
            <span>{countLabel(player.kills, 'Op kill')} out of {countLabel(summary.operator.kills, 'Op kill')}</span>
            <span>{countLabel(player.first_kills, 'first kill')}</span>
          </li>
        ))}
      </ul> : <p>No Op kills recorded.</p>}
      {side === 'defense' ? <>
        <h3>Site hits</h3>
        <p>Site hits are measured on attack.</p>
      </> : <>
      <h3>Site split</h3>
      {siteCategories.length ? <table className="sheet-table">
        <thead><tr><th>Round type</th><th>Sites</th><th>Plants</th></tr></thead>
        <tbody>{siteCategories.map(category => <tr key={category.round_type}>
          <td>{category.round_type === 'half' ? 'Half buy' : category.round_type[0].toUpperCase() + category.round_type.slice(1)}</td>
          <td>{category.sites.map(site => `${site.site} ${site.count} of ${countLabel(site.n, 'round')} (${Math.round(site.percentage)}%)`).join(', ') || 'No plants'}</td>
          <td>{countLabel(category.planted, 'plant')} / {countLabel(category.rounds, 'round')}</td>
        </tr>)}</tbody>
      </table> : <p>No site hit data.</p>}
      </>}
    </section>
  )
}

function Footer() {
  return <footer className="page-footer">Data: GRID official match data, VCT Americas, Masters, Game Changers NA. Tells is not endorsed by Riot Games.</footer>
}
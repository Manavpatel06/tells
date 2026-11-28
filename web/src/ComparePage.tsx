import { useEffect, useState } from 'react'
import { TeamPicker } from './components/TeamPicker'
import { countLabel, displayName, sortHabits, sortOperatorPlayers } from './data/format'
import {
  matchupSentence,
  oppositeSide,
  parseCompareSearch,
  serializeCompareSelection,
  sharedMaps,
  swapCompareSide,
} from './data/compareState'
import type { CompareSelection } from './data/compareState'
import { loadIndex, loadMap, loadTeamAll, loadTeamMap } from './data/loader'
import type {
  AllMapOperatorSide,
  DataIndex,
  MapData,
  Side,
  SideSummary,
  TeamAllData,
  TeamIndexEntry,
  TeamMapData,
} from './data/types'
import { BoardMap } from './map/BoardMap'

interface CompareTeamData {
  allMaps: TeamAllData
  teamMap: TeamMapData | null
}

interface CompareData {
  map: MapData | null
  teamA: CompareTeamData
  teamB: CompareTeamData
}

function bestSharedMap(teamA: TeamIndexEntry, teamB: TeamIndexEntry): string {
  const teamBMaps = new Map(teamB.maps.map(map => [map.slug, map.games]))
  return [...sharedMaps(teamA, teamB)]
    .sort((left, right) => (right.games + (teamBMaps.get(right.slug) ?? 0)) - (left.games + (teamBMaps.get(left.slug) ?? 0)))[0]?.slug
    ?? [...teamA.maps].sort((left, right) => right.games - left.games || left.name.localeCompare(right.name))[0]?.slug
    ?? [...teamB.maps].sort((left, right) => right.games - left.games || left.name.localeCompare(right.name))[0]?.slug
    ?? ''
}

function chooseTeam(index: DataIndex, slug: string, fallbackSlug: string | null): TeamIndexEntry | undefined {
  const requested = index.teams.find(team => team.slug === slug && team.slug !== fallbackSlug)
  if (requested) return requested
  const fallback = fallbackSlug ? index.teams.find(team => team.slug === fallbackSlug) : undefined
  return fallback ?? [...index.teams].sort((left, right) => left.name.localeCompare(right.name))[0]
}

function resolvedSelection(selection: CompareSelection, index: DataIndex): CompareSelection {
  const teamA = chooseTeam(index, selection.teamA, null)
  if (!teamA) return selection
  const defaultTeamB = index.teams.find(team => team.slug === 'sentinels' && team.slug !== teamA.slug)?.slug
    ?? [...index.teams]
      .filter(team => team.slug !== teamA.slug)
      .sort((left, right) => left.name.localeCompare(right.name))[0]?.slug
    ?? teamA.slug
  const teamB = index.teams.find(team => team.slug === selection.teamB && team.slug !== teamA.slug)
    ?? index.teams.find(team => team.slug === defaultTeamB)
  if (!teamB) return selection
  const knownMap = index.maps.some(map => map.slug === selection.mapSlug)
  return {
    ...selection,
    teamA: teamA.slug,
    teamB: teamB.slug,
    mapSlug: knownMap && selection.mapSlug ? selection.mapSlug : bestSharedMap(teamA, teamB),
  }
}

export function ComparePage() {
  const [index, setIndex] = useState<DataIndex | null>(null)
  const [selection, setSelection] = useState(() => parseCompareSearch(window.location.search))
  const [resolved, setResolved] = useState(false)
  const [data, setData] = useState<CompareData | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let active = true
    loadIndex()
      .then(result => {
        if (active) setIndex(result)
      })
      .catch(() => {
        if (active) setError('Scouting data could not be loaded. Check the connection and try again.')
      })
    return () => { active = false }
  }, [])

  useEffect(() => {
    if (!index || resolved) return
    setSelection(current => resolvedSelection(current, index))
    setResolved(true)
  }, [index, resolved])

  useEffect(() => {
    if (!resolved || !index) return
    const url = serializeCompareSelection(selection)
    if (`${window.location.pathname}${window.location.search}` !== url) {
      window.history.replaceState(null, '', url)
    }
  }, [index, resolved, selection])

  useEffect(() => {
    const handlePopState = () => {
      const current = parseCompareSearch(window.location.search)
      setSelection(index ? resolvedSelection(current, index) : current)
    }
    window.addEventListener('popstate', handlePopState)
    return () => window.removeEventListener('popstate', handlePopState)
  }, [index])

  const teamA = index?.teams.find(team => team.slug === selection.teamA) ?? null
  const teamB = index?.teams.find(team => team.slug === selection.teamB) ?? null
  const mapEntry = index?.maps.find(map => map.slug === selection.mapSlug) ?? null
  const commonMaps = teamA && teamB ? sharedMaps(teamA, teamB) : []

  useEffect(() => {
    if (!index || !resolved || !teamA || !teamB) return
    let active = true
    setIsLoading(true)
    setError(null)
    setData(null)
    const mapRequest = selection.mapSlug ? loadMap(selection.mapSlug) : Promise.resolve(null)
    const loadTeam = async (team: TeamIndexEntry): Promise<CompareTeamData> => {
      const teamMapRequest = team.maps.some(map => map.slug === selection.mapSlug)
        ? loadTeamMap(team.slug, selection.mapSlug)
        : Promise.resolve(null)
      const [allMaps, teamMap] = await Promise.all([loadTeamAll(team.slug), teamMapRequest])
      return { allMaps, teamMap }
    }
    Promise.all([mapRequest, loadTeam(teamA), loadTeam(teamB)])
      .then(([map, first, second]) => {
        if (active) setData({ map, teamA: first, teamB: second })
      })
      .catch(() => {
        if (active) setError('Scouting data could not be loaded. Check the connection and try again.')
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })
    return () => { active = false }
  }, [index, resolved, selection.mapSlug, teamA, teamB])

  const updateSelection = (next: CompareSelection, teamsChanged = false) => {
    if (!index) return
    let normalized = next
    const nextA = index.teams.find(team => team.slug === next.teamA)
    const nextB = index.teams.find(team => team.slug === next.teamB)
    if (!nextA || !nextB) return
    if (teamsChanged) {
      const nextShared = sharedMaps(nextA, nextB)
      if (nextShared.length && !nextShared.some(map => map.slug === next.mapSlug)) {
        normalized = { ...next, mapSlug: bestSharedMap(nextA, nextB) }
      } else if (!next.mapSlug) {
        normalized = { ...next, mapSlug: bestSharedMap(nextA, nextB) }
      }
    }
    setSelection(normalized)
    window.history.pushState(null, '', serializeCompareSelection(normalized))
  }

  const changeTeamA = (team: TeamIndexEntry) => updateSelection({ ...selection, teamA: team.slug }, true)
  const changeTeamB = (team: TeamIndexEntry) => updateSelection({ ...selection, teamB: team.slug }, true)
  const changeSide = (side: Side) => updateSelection({ ...selection, side })
  const changeMap = (mapSlug: string) => updateSelection({ ...selection, mapSlug })

  if (error) {
    return <main className="app-shell"><CompareBackLink /><section className="state-panel"><p>{error}</p><button className="plain-button" type="button" onClick={() => window.location.reload()}>Try again</button></section></main>
  }
  if (!index || !resolved || isLoading) {
    return <main className="app-shell"><CompareBackLink /><p className="loading-state" role="status">Loading scouting data…</p></main>
  }
  if (!teamA || !teamB) {
    return <main className="app-shell"><CompareBackLink /><section className="state-panel"><p>Two teams are needed to compare scouting data.</p></section></main>
  }
  if (!data) {
    return <main className="app-shell"><CompareBackLink /><section className="state-panel"><p>Scouting data could not be loaded.</p></section></main>
  }

  const mapName = displayName(data.map?.name ?? mapEntry?.name ?? selection.mapSlug)
  const teamAGames = data.teamA.teamMap?.games ?? 0
  const teamBGames = data.teamB.teamMap?.games ?? 0
  const nonSharedMap = selection.mapSlug && !commonMaps.some(map => map.slug === selection.mapSlug)
  const availableMaps = commonMaps.map(map => displayName(map.name)).join(', ')

  return (
    <main className="app-shell compare-page">
      <header className="compare-header">
        <div className="compare-team-pickers">
          <div className="compare-picker">
            <span>Team A</span>
            <TeamPicker id="compare-team-a-search" team={teamA} teams={index.teams} excludeSlug={teamB.slug} onChange={changeTeamA} />
          </div>
          <div className="compare-picker">
            <span>Team B</span>
            <TeamPicker id="compare-team-b-search" team={teamB} teams={index.teams} excludeSlug={teamA.slug} onChange={changeTeamB} />
          </div>
        </div>
        <div className="compare-controls">
          <label className="map-control">
            <span className="visually-hidden">Map both teams have</span>
            <select aria-label="Map both teams have" value={selection.mapSlug} disabled={!commonMaps.length} onChange={event => changeMap(event.target.value)}>
              {nonSharedMap && <option value={selection.mapSlug} disabled>{mapName} — not shared</option>}
              {commonMaps.map(map => <option value={map.slug} key={map.slug}>{displayName(map.name)}</option>)}
            </select>
          </label>
          <div className="side-control" role="group" aria-label="Team A side">
            <button type="button" aria-pressed={selection.side === 'attack'} onClick={() => changeSide('attack')}>Attack</button>
            <button type="button" aria-pressed={selection.side === 'defense'} onClick={() => changeSide('defense')}>Defense</button>
          </div>
          <button className="plain-button swap-button" type="button" onClick={() => updateSelection(swapCompareSide(selection))}>Swap sides</button>
          <button className="print-button" type="button" onClick={() => window.print()}>Print compare</button>
          <CompareBackLink />
        </div>
      </header>
      <p className="compare-matchup">
        {matchupSentence(teamA.name, teamB.name, mapName, selection.side, teamAGames, teamBGames)}
      </p>
      <p className="compare-map-note">
        {availableMaps ? `Maps both teams have: ${availableMaps}.` : 'These teams have no maps in common.'}
      </p>
      <section className="compare-grid" aria-label="Team comparison">
        <CompareColumn
          label="Team A"
          team={teamA}
          side={selection.side}
          map={data.map}
          teamData={data.teamA}
          mapName={mapName}
          mapSlug={selection.mapSlug}
        />
        <CompareColumn
          label="Team B"
          team={teamB}
          side={oppositeSide(selection.side)}
          map={data.map}
          teamData={data.teamB}
          mapName={mapName}
          mapSlug={selection.mapSlug}
        />
      </section>
      <Footer />
    </main>
  )
}

function CompareBackLink() {
  return <a className="plain-button compare-back" href="/">Back to board</a>
}

function CompareColumn({
  label,
  team,
  side,
  map,
  teamData,
  mapName,
  mapSlug,
}: {
  label: string
  team: TeamIndexEntry
  side: Side
  map: MapData | null
  teamData: CompareTeamData
  mapName: string
  mapSlug: string
}) {
  const summary: SideSummary | null = teamData.teamMap?.sides[side] ?? null
  const habits = summary ? sortHabits(summary.habits) : []
  const operator: AllMapOperatorSide = teamData.allMaps.sides[side]
  const players = sortOperatorPlayers(operator.players).slice(0, 2)

  return (
    <article className={`compare-column side-${side}`}>
      <header className="compare-column-header">
        <h2>{label}: {team.name}</h2>
        <span>{side === 'attack' ? 'Attack' : 'Defense'}</span>
      </header>
      {map && (
        <BoardMap
          map={map}
          side={side}
          view="utility"
          habits={habits}
          operatorSpots={[]}
          selectedHabit={null}
          hoveredHabit={null}
          pinLimit={5}
          onSelectHabit={() => {}}
          onHoverHabit={() => {}}
        />
      )}
      {!summary && <p className="compare-empty">No games on {mapName || 'this map'} for {team.name} in this data. Pick another map.</p>}
      {summary && (
        <section className="compare-section" aria-label={`${team.name} utility habits`}>
          <div className="compare-section-heading"><h3>Utility habits</h3><span>Top {Math.min(5, habits.length)}</span></div>
          {habits.length ? (
            <ol className="compare-habits">
              {habits.slice(0, 5).map((habit, index) => (
                <li className="compare-habit-row" key={`${habit.agent}:${habit.ability}:${habit.x}:${habit.y}`}>
                  <span className="rank-number">{index + 1}</span>
                  <span className="compare-habit-copy">
                    <span className="habit-title"><strong>{displayName(habit.agent)}</strong><span>{displayName(habit.ability)}</span></span>
                    <span className="frequency-line">{habit.rounds} of {countLabel(habit.n, 'round')}, {Math.round(habit.percentage)}%</span>
                    <span className="timing-line">median {habit.timing.median.toFixed(1)} s after barrier drop</span>
                    {habit.thin_sample && <span className="sample-flag">Thin sample, n={habit.n}</span>}
                  </span>
                </li>
              ))}
            </ol>
          ) : <p className="empty-panel">No utility habits recorded for this side.</p>}
        </section>
      )}
      <section className="compare-section" aria-label={`${team.name} Operator profile across all maps`}>
        <div className="compare-section-heading"><h3>Operator</h3><span>All maps, {countLabel(operator.kills, 'Op kill')}</span></div>
        {players.length ? (
          <ol className="operator-list">
            {players.map((player, index) => (
              <li className="operator-row" key={player.name}>
                <span className="rank-number">{index + 1}</span>
                <div className="operator-copy">
                  <strong>{player.name}</strong>
                  <span>{player.kills} of {player.operator_kills_n} Op kills, {countLabel(player.first_kills, 'first kill')}</span>
                </div>
              </li>
            ))}
          </ol>
        ) : <p className="empty-panel">No Op kills recorded on this side across all maps.</p>}
      </section>
      {summary && side === 'attack' && <SiteSummary siteHits={summary.site_hits} teamName={team.name} />}
      {!map && summary && <p className="compare-empty">No map footprint is available for {displayName(mapSlug)}.</p>}
    </article>
  )
}

function SiteSummary({ siteHits, teamName }: { siteHits: SideSummary['site_hits']; teamName: string }) {
  const roundOrder = ['pistol', 'eco', 'half', 'full', 'unknown']
  const sorted = [...siteHits].filter(category => category.rounds > 0).sort((left, right) => {
    const leftIndex = roundOrder.indexOf(left.round_type)
    const rightIndex = roundOrder.indexOf(right.round_type)
    return (leftIndex < 0 ? roundOrder.length : leftIndex) - (rightIndex < 0 ? roundOrder.length : rightIndex)
  })

  return (
    <section className="compare-section compare-sites" aria-label={`${teamName} attack site split`}>
      <div className="compare-section-heading"><h3>Site hits</h3><span>Attack</span></div>
      {sorted.length ? sorted.map(category => (
        <section className="round-type" key={category.round_type}>
          <div className="round-type-heading">
            <h4>{category.round_type === 'half' ? 'Half buy' : category.round_type === 'unknown' ? 'Other' : `${category.round_type.charAt(0).toUpperCase()}${category.round_type.slice(1)}`}</h4>
            <span>{countLabel(category.rounds, 'round')}, {countLabel(category.planted, 'plant')}</span>
          </div>
          {category.sites.length ? (
            <ul className="site-list">
              {category.sites.map(site => (
                <li className="site-row" key={site.site}>
                  <span>{site.site}</span>
                  <span>{site.count} of {countLabel(site.n, 'attack round')}, {Math.round(site.percentage)}%</span>
                  {site.thin_sample && <span className="sample-flag">Thin sample, n={site.n}</span>}
                </li>
              ))}
            </ul>
          ) : <p className="empty-panel">No plants recorded.</p>}
        </section>
      )) : <p className="empty-panel">No site hits recorded.</p>}
    </section>
  )
}

function Footer() {
  return <footer className="page-footer">GRID official match data. Tells is not endorsed by Riot Games.</footer>
}
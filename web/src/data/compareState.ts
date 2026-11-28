import type { Side, TeamIndexEntry, TeamMapIndex } from './types'

export interface CompareSelection {
  teamA: string
  teamB: string
  mapSlug: string
  side: Side
}

export function parseCompareSearch(search: string): CompareSelection {
  const query = new URLSearchParams(search)
  return {
    teamA: query.get('a') || 'cloud9',
    teamB: query.get('b') || 'sentinels',
    mapSlug: query.get('map') || '',
    side: query.get('side') === 'defense' ? 'defense' : 'attack',
  }
}

export function serializeCompareSelection(selection: CompareSelection): string {
  const query = new URLSearchParams({
    a: selection.teamA,
    b: selection.teamB,
    map: selection.mapSlug,
    side: selection.side,
  })
  return `/compare?${query.toString()}`
}

export function oppositeSide(side: Side): Side {
  return side === 'attack' ? 'defense' : 'attack'
}

export function swapCompareSide(selection: CompareSelection): CompareSelection {
  return { ...selection, side: oppositeSide(selection.side) }
}

export function sharedMaps(teamA: TeamIndexEntry, teamB: TeamIndexEntry): TeamMapIndex[] {
  const teamBMaps = new Set(teamB.maps.map(map => map.slug))
  return teamA.maps
    .filter(map => teamBMaps.has(map.slug))
    .sort((left, right) => left.name.localeCompare(right.name))
}

export function matchupSentence(
  teamA: string,
  teamB: string,
  mapName: string,
  side: Side,
  teamAGames: number,
  teamBGames: number,
): string {
  return `${teamA} ${side} vs ${teamB} ${oppositeSide(side)} on ${mapName}: ${teamAGames} and ${teamBGames} games in this data.`
}
import { describe, expect, it } from 'vitest'
import {
  matchupSentence,
  oppositeSide,
  parseCompareSearch,
  serializeCompareSelection,
  sharedMaps,
  swapCompareSide,
} from './compareState'
import type { TeamIndexEntry } from './types'

const teamA: TeamIndexEntry = {
  name: 'Cloud9',
  slug: 'cloud9',
  maps: [
    { name: 'Lotus', slug: 'lotus', games: 13 },
    { name: 'Bind', slug: 'bind', games: 8 },
  ],
}
const teamB: TeamIndexEntry = {
  name: 'Sentinels',
  slug: 'sentinels',
  maps: [
    { name: 'Lotus', slug: 'lotus', games: 14 },
    { name: 'Ascent', slug: 'ascent', games: 9 },
    { name: 'Bind', slug: 'bind', games: 7 },
  ],
}

describe('compare URL state and matchup helpers', () => {
  it('parses valid URL state and serializes selections back to the compare URL', () => {
    const selection = parseCompareSearch('?a=cloud9&b=sentinels&map=lotus&side=defense')
    expect(selection).toEqual({ teamA: 'cloud9', teamB: 'sentinels', mapSlug: 'lotus', side: 'defense' })
    expect(serializeCompareSelection(selection)).toBe('/compare?a=cloud9&b=sentinels&map=lotus&side=defense')
    expect(parseCompareSearch('?side=invalid').side).toBe('attack')
  })

  it('pairs each team on opposite sides and swaps the selected side', () => {
    expect(oppositeSide('attack')).toBe('defense')
    expect(oppositeSide('defense')).toBe('attack')
    expect(swapCompareSide({ teamA: 'cloud9', teamB: 'sentinels', mapSlug: 'lotus', side: 'attack' }))
      .toEqual({ teamA: 'cloud9', teamB: 'sentinels', mapSlug: 'lotus', side: 'defense' })
  })

  it('returns only maps available to both teams, sorted by map name', () => {
    expect(sharedMaps(teamA, teamB).map(map => map.slug)).toEqual(['bind', 'lotus'])
  })

  it('states the matchup, sides, map, and per-team game counts', () => {
    expect(matchupSentence('Cloud9', 'Sentinels', 'Lotus', 'attack', 13, 14))
      .toBe('Cloud9 attack vs Sentinels defense on Lotus: 13 and 14 games in this data.')
  })
})
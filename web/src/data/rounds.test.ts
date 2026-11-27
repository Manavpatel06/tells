import { describe, expect, it } from 'vitest'
import { getPageState } from './pageState'
import { formatHabitFrequency, habitSentenceForFilter, habitsForFilter, sortHabitsForRoundType } from './rounds'
import type { Habit } from './types'

const habit = (agent: string, rates: Record<string, { k: number; n: number }>): Habit => ({
  side: 'attack',
  agent,
  ability: 'Poison Cloud',
  x: 100,
  y: 200,
  aim: [1, 0],
  casts: 8,
  rounds: 8,
  n: 20,
  percentage: 40,
  wilson_90: [25, 56],
  thin_sample: false,
  occasional: false,
  timing: { q1: 0.2, median: 0.4, q3: 1.1 },
  players: [],
  round_type_counts: Object.fromEntries(
    Object.entries(rates).map(([type, value]) => [type, {
      ...value,
      percentage: value.n ? 100 * value.k / value.n : 0,
      wilson_90: [0, 100],
      thin_sample: value.n < 8,
    }]),
  ) as NonNullable<Habit['round_type_counts']>,
})

describe('app loading state', () => {
  it('keeps the page loading until index, selection, and team data are ready', () => {
    expect(getPageState({ indexLoaded: false, selectionResolved: false, isLoading: true, error: null, missingMap: false, hasMatchup: false })).toBe('loading')
    expect(getPageState({ indexLoaded: true, selectionResolved: true, isLoading: true, error: null, missingMap: false, hasMatchup: false })).toBe('loading')
  })

  it('shows missing-map state only after loading has finished', () => {
    expect(getPageState({ indexLoaded: true, selectionResolved: true, isLoading: true, error: null, missingMap: true, hasMatchup: false })).toBe('loading')
    expect(getPageState({ indexLoaded: true, selectionResolved: true, isLoading: false, error: null, missingMap: true, hasMatchup: false })).toBe('missing')
    expect(getPageState({ indexLoaded: true, selectionResolved: true, isLoading: false, error: null, missingMap: false, hasMatchup: false })).toBe('error')
  })
})

describe('round-filtered habits', () => {
  it('ranks by the selected round type rate and hides habits below three rounds', () => {
    const habits = [
      habit('Viper', { eco: { k: 4, n: 10 } }),
      habit('Omen', { eco: { k: 5, n: 8 } }),
      habit('Sage', { eco: { k: 2, n: 3 } }),
    ]
    expect(sortHabitsForRoundType(habits, 'eco').map(item => item.agent)).toEqual(['Omen', 'Viper'])
  })

  it('shows filtered numerators, denominators, and side/type wording', () => {
    const item = habit('Viper', { pistol: { k: 6, n: 9 } })
    expect(formatHabitFrequency(item, 'attack', 'pistol')).toBe('6 of 9 attack pistols, 67%')
  })

  it('rounds Wilson bounds to whole percents in the habit sentence', () => {
    const item = {
      ...habit('Viper', { pistol: { k: 6, n: 9 } }),
      rounds: 37,
      n: 135,
      percentage: 27.4,
      wilson_90: [19.9, 31.3] as [number, number],
    }
    expect(habitSentenceForFilter(item, 'attack', 'all'))
      .toBe('Viper casts Poison Cloud from the same spot in 37 of 135 attack rounds (27%, 90% range 20–31%), usually 0.4 s after barrier drop.')
  })

  it('uses the dedicated pistol list instead of the all-round list', () => {
    const regular = habit('Viper', { pistol: { k: 4, n: 9 } })
    const pistol = habit('Omen', { pistol: { k: 3, n: 4 } })
    expect(habitsForFilter([regular], [pistol], 'pistol').map(item => item.agent)).toEqual(['Omen'])
  })
})
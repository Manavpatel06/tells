import { describe, expect, it } from 'vitest'
import { countLabel, displayName, formatOperatorShare, formatRate, formatTiming, habitSentence, sortHabits } from './format'
import type { Habit, OperatorPlayer } from './types'

const sampleHabit = (agent: string, rounds: number): Habit => ({
  side: 'attack',
  agent,
  ability: 'Poison Cloud',
  x: 100,
  y: 200,
  aim: [1, 0],
  casts: rounds,
  rounds,
  n: 100,
  percentage: rounds,
  wilson_90: [21, 34],
  thin_sample: false,
  occasional: false,
  timing: { q1: 0.2, median: 0.4, q3: 1.1 },
  players: [{ name: 'Player One', casts: rounds }],
})

describe('display shaping', () => {
  it('uses singular labels for one Op kill, first kill, and round', () => {
    expect(countLabel(1, 'Op kill')).toBe('1 Op kill')
    expect(countLabel(1, 'first kill')).toBe('1 first kill')
    expect(countLabel(1, 'round')).toBe('1 round')
    expect(countLabel(2, 'round')).toBe('2 rounds')
  })
  it('sorts habits by round count, with stable readable tie breaks', () => {
    expect(sortHabits([sampleHabit('Sage', 12), sampleHabit('Viper', 37), sampleHabit('Fade', 37)]).map(habit => habit.agent))
      .toEqual(['Fade', 'Viper', 'Sage'])
  })

  it('shows numerators, denominators, and Wilson bounds beside a percentage', () => {
    expect(formatRate({ count: 37, n: 135, percentage: 27.4, wilson_90: [21, 34], thin_sample: false }, 'rounds'))
      .toBe('37 of 135 rounds, 27% (90% range 21–34%)')
  })

  it('builds a concise habit sentence and timing label from aggregate fields', () => {
    const habit = { ...sampleHabit('Viper', 37), percentage: 27.4, n: 135 }
    expect(habitSentence(habit, 'attack'))
      .toBe('Viper casts Poison Cloud from the same spot in 37 of 135 attack rounds (27%, 90% range 21–34%), usually 0.4 s after barrier drop.')
    expect(formatTiming(habit)).toBe('median 0.4 s after barrier drop (middle half 0.2–1.1 s)')
  })

  it('formats an Operator share with kill counts and its interval', () => {
    const player: OperatorPlayer = {
      name: 'Player One',
      kills: 12,
      first_kills: 4,
      share_percentage: 40,
      share_wilson_90: [25, 56],
      operator_kills_n: 30,
      rounds_played: 60,
      thin_sample: false,
    }
    expect(formatOperatorShare(player)).toBe('12 of 30 Op kills, 40% (90% range 25–56%)')
  })

  it('cleans up lower-case feed names without changing mixed-case names', () => {
    expect(displayName('poison-cloud')).toBe('Poison Cloud')
    expect(displayName('KAY/O')).toBe('KAY/O')
  })
})
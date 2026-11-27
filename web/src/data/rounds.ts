import { countLabel, displayName, sortHabits } from './format'
import type { Habit, HabitRoundCount, RoundFilter, RoundType, Side } from './types'

const roundLabels: Record<RoundType, string> = {
  pistol: 'pistol',
  eco: 'eco round',
  half: 'half buy',
  full: 'full buy',
}

export function habitRoundRate(habit: Habit, filter: RoundFilter): HabitRoundCount {
  if (filter === 'all') {
    return {
      k: habit.rounds,
      n: habit.n,
      percentage: habit.percentage,
      wilson_90: habit.wilson_90,
      thin_sample: habit.thin_sample,
    }
  }
  return habit.round_type_counts?.[filter] ?? {
    k: 0,
    n: 0,
    percentage: 0,
    wilson_90: [0, 0],
    thin_sample: true,
  }
}

export function sortHabitsForRoundType(habits: Habit[], roundType: RoundType): Habit[] {
  return habits
    .filter(habit => habitRoundRate(habit, roundType).k >= 3)
    .sort((left, right) => {
      const leftRate = habitRoundRate(left, roundType)
      const rightRate = habitRoundRate(right, roundType)
      return rightRate.k / rightRate.n - leftRate.k / leftRate.n
        || rightRate.k - leftRate.k
        || left.agent.localeCompare(right.agent)
        || left.ability.localeCompare(right.ability)
    })
}

export function habitsForFilter(
  habits: Habit[],
  pistolHabits: Habit[],
  filter: RoundFilter,
): Habit[] {
  if (filter === 'all') return sortHabits(habits)
  if (filter === 'pistol') return sortHabitsForRoundType(pistolHabits, filter)
  return sortHabitsForRoundType(habits, filter)
}

export function formatHabitFrequency(habit: Habit, side: Side, filter: RoundFilter): string {
  const rate = habitRoundRate(habit, filter)
  const counts = filter === 'all'
    ? countLabel(rate.n, 'round')
    : countLabel(rate.n, `${side} ${roundLabels[filter]}`)
  return `${rate.k} of ${counts}, ${Math.round(rate.percentage)}%`
}

export function habitSentenceForFilter(habit: Habit, side: Side, filter: RoundFilter): string {
  const rate = habitRoundRate(habit, filter)
  const rounds = filter === 'all'
    ? countLabel(rate.n, `${side} round`)
    : countLabel(rate.n, `${side} ${roundLabels[filter]}`)
  const range = `${Math.round(rate.wilson_90[0])}–${Math.round(rate.wilson_90[1])}%`
  return `${displayName(habit.agent)} casts ${displayName(habit.ability)} from the same spot in ${rate.k} of ${rounds} (${Math.round(rate.percentage)}%, 90% range ${range}), usually ${habit.timing.median.toFixed(1)} s after barrier drop.`
}
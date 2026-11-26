import type { Habit, OperatorPlayer, RateFields, Side, SiteHit } from './types'

export function sortHabits(habits: Habit[]): Habit[] {
  return [...habits].sort(
    (left, right) =>
      right.rounds - left.rounds ||
      left.agent.localeCompare(right.agent) ||
      left.ability.localeCompare(right.ability),
  )
}

export function sortOperatorPlayers(players: OperatorPlayer[]): OperatorPlayer[] {
  return [...players].sort((left, right) => right.kills - left.kills || left.name.localeCompare(right.name))
}

export function displayName(value: string): string {
  const spaced = value.replace(/[-_]+/g, ' ')
  if (spaced !== spaced.toLocaleLowerCase()) return spaced
  return spaced.replace(/\b[a-z]/g, letter => letter.toLocaleUpperCase())
}

export function formatPercent(value: number): string {
  return `${Math.round(value)}%`
}

export function countLabel(count: number, singular: string): string {
  return `${count} ${count === 1 ? singular : `${singular}s`}`
}

export function formatWilsonRange([low, high]: [number, number]): string {
  return `${Math.round(low)}–${Math.round(high)}%`
}

export function formatRate(rate: RateFields, noun: string): string {
  return `${rate.count} of ${rate.n} ${noun}, ${formatPercent(rate.percentage)} (90% range ${formatWilsonRange(rate.wilson_90)})`
}

export function habitSentence(habit: Habit, side: Side): string {
  return `${displayName(habit.agent)} casts ${displayName(habit.ability)} from the same spot in ${habit.rounds} of ${countLabel(habit.n, `${side} round`)} (${formatPercent(habit.percentage)}, 90% range ${formatWilsonRange(habit.wilson_90)}), usually ${habit.timing.median.toFixed(1)} s after barrier drop.`
}

export function formatTiming(habit: Habit): string {
  return `median ${habit.timing.median.toFixed(1)} s after barrier drop (middle half ${habit.timing.q1.toFixed(1)}–${habit.timing.q3.toFixed(1)} s)`
}

export function formatOperatorShare(player: OperatorPlayer): string {
  return `${player.kills} of ${player.operator_kills_n} Op kills, ${formatPercent(player.share_percentage)} (90% range ${formatWilsonRange(player.share_wilson_90)})`
}

export function siteRate(site: SiteHit): RateFields {
  return {
    count: site.count,
    n: site.n,
    percentage: site.percentage,
    wilson_90: site.wilson_90,
    thin_sample: site.thin_sample,
  }
}
export type Side = 'attack' | 'defense'
export type View = 'utility' | 'operator' | 'sites'
export type RoundType = 'pistol' | 'eco' | 'half' | 'full'
export type RoundFilter = 'all' | RoundType

export interface RateFields {
  count: number
  n: number
  percentage: number
  wilson_90: [number, number]
  thin_sample: boolean
}

export interface TeamMapIndex {
  name: string
  slug: string
  games: number
}

export interface TeamIndexEntry {
  name: string
  slug: string
  maps: TeamMapIndex[]
}

export interface MapIndexEntry {
  name: string
  slug: string
}

export interface DataIndex {
  teams: TeamIndexEntry[]
  maps: MapIndexEntry[]
  data_date_range: { start: string | null; end: string | null }
  generated_at: string
}

export interface MapBounds {
  min_x: number
  min_y: number
  max_x: number
  max_y: number
}

export interface MapSite {
  site: string
  x: number
  y: number
  plants: number
}

export interface Footprint {
  width: number
  height: number
  intensity: number[]
}

export interface MapData {
  name: string
  slug: string
  bounds: [number, number, number, number] | null
  sites: MapSite[]
  footprint: Footprint
}

export interface HabitPlayer {
  name: string
  casts: number
}

export interface HabitRoundCount {
  k: number
  n: number
  percentage: number
  wilson_90: [number, number]
  thin_sample: boolean
}

export interface Habit {
  side: Side
  agent: string
  ability: string
  x: number
  y: number
  aim: [number, number]
  casts: number
  rounds: number
  n: number
  percentage: number
  wilson_90: [number, number]
  thin_sample: boolean
  occasional: boolean
  round_type_counts?: Record<RoundType, HabitRoundCount>
  timing: { q1: number; median: number; q3: number }
  players: HabitPlayer[]
}

export interface OperatorPlayer {
  name: string
  kills: number
  first_kills: number
  share_percentage: number
  share_wilson_90: [number, number]
  operator_kills_n: number
  rounds_played: number
  thin_sample: boolean
}

export interface OperatorSpot {
  x: number
  y: number
  kills: number
  first_kills: number
}

export interface OperatorProfile {
  kills: number
  first_kills: number
  players: OperatorPlayer[]
  spots: OperatorSpot[]
}

export interface OperatorMapCount {
  name: string
  slug: string
  kills: number
  first_kills: number
}

export interface AllMapOperatorPlayer extends OperatorPlayer {
  map_counts: OperatorMapCount[]
}

export interface AllMapOperatorSide {
  kills: number
  first_kills: number
  players: AllMapOperatorPlayer[]
  spots: OperatorSpot[]
}

export interface TeamAllData {
  team: { name: string; slug: string }
  games: number
  maps: number
  sides: Record<Side, AllMapOperatorSide>
}

export interface SiteHit {
  site: string
  x: number
  y: number
  count: number
  n: number
  percentage: number
  wilson_90: [number, number]
  thin_sample: boolean
  median_plant_time: number | null
}

export interface SiteRoundType {
  round_type: string
  rounds: number
  planted: number
  no_plant: number
  sites: SiteHit[]
}

export interface SideSummary {
  rounds: number
  habits: Habit[]
  pistol_habits?: Habit[]
  operator: OperatorProfile
  site_hits: SiteRoundType[]
}

export interface TeamMapData {
  team: { name: string; slug: string }
  map: { name: string; slug: string }
  games: number
  sides: Record<Side, SideSummary>
}

export interface MatchupData {
  index: DataIndex
  map: MapData
  teamMap: TeamMapData
  allMaps: TeamAllData
}
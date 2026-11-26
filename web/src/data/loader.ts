import type { DataIndex, MapData, TeamAllData, TeamMapData } from './types'

const cache = new Map<string, Promise<unknown>>()

async function loadJson<T>(path: string): Promise<T> {
  const cached = cache.get(path)
  if (cached) return cached as Promise<T>

  const request = fetch(path).then(async response => {
    if (!response.ok) throw new Error(`Could not load scouting data (${response.status}).`)
    return response.json() as Promise<T>
  })
  cache.set(path, request)
  try {
    return await request
  } catch (error) {
    cache.delete(path)
    throw error
  }
}

export function loadIndex(): Promise<DataIndex> {
  return loadJson<DataIndex>('/data/index.json')
}

export function loadMap(slug: string): Promise<MapData> {
  return loadJson<MapData>(`/data/maps/${encodeURIComponent(slug)}.json`)
}

export function loadTeamMap(teamSlug: string, mapSlug: string): Promise<TeamMapData> {
  return loadJson<TeamMapData>(
    `/data/teams/${encodeURIComponent(teamSlug)}/${encodeURIComponent(mapSlug)}.json`,
  )
}

export function loadTeamAll(teamSlug: string): Promise<TeamAllData> {
  return loadJson<TeamAllData>(`/data/teams/${encodeURIComponent(teamSlug)}/_all.json`)
}
export interface PageStateInput {
  indexLoaded: boolean
  selectionResolved: boolean
  isLoading: boolean
  error: string | null
  missingMap: boolean
  hasMatchup: boolean
}

export type PageState = 'error' | 'loading' | 'missing' | 'ready'

export function getPageState(state: PageStateInput): PageState {
  if (state.error) return 'error'
  if (!state.indexLoaded || !state.selectionResolved || state.isLoading) return 'loading'
  if (state.missingMap) return 'missing'
  if (!state.hasMatchup) return 'error'
  return 'ready'
}
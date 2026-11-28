import { useEffect, useState } from 'react'
import { countLabel } from '../data/format'
import type { TeamIndexEntry } from '../data/types'

interface TeamPickerProps {
  id: string
  team: TeamIndexEntry
  teams: TeamIndexEntry[]
  excludeSlug?: string
  onChange: (team: TeamIndexEntry) => void
}

export function TeamPicker({ id, team, teams, excludeSlug, onChange }: TeamPickerProps) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const availableTeams = teams.filter(item => item.slug !== excludeSlug)
  const matchingTeams = availableTeams.filter(item => item.name.toLocaleLowerCase().includes(query.toLocaleLowerCase()))

  useEffect(() => {
    if (!open) return
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }
    window.addEventListener('keydown', handleEscape)
    return () => window.removeEventListener('keydown', handleEscape)
  }, [open])

  const selectTeam = (nextTeam: TeamIndexEntry) => {
    onChange(nextTeam)
    setOpen(false)
    setQuery('')
  }

  return (
    <div className="team-picker-wrap">
      <button
        className="team-title"
        type="button"
        aria-expanded={open}
        aria-haspopup="listbox"
        onClick={() => setOpen(current => !current)}
      >
        {team.name} <span className="picker-chevron" aria-hidden="true" />
      </button>
      {open && (
        <div className="team-picker">
          <label className="visually-hidden" htmlFor={id}>Search teams</label>
          <input
            id={id}
            type="search"
            placeholder="Search teams"
            value={query}
            onChange={event => setQuery(event.target.value)}
            autoFocus
          />
          <div className="team-options" role="listbox" aria-label="Teams">
            {matchingTeams.map(item => (
              <button
                key={item.slug}
                type="button"
                role="option"
                aria-selected={item.slug === team.slug}
                onClick={() => selectTeam(item)}
              >
                <span>{item.name}</span><span>{countLabel(item.maps.length, 'map')}</span>
              </button>
            ))}
            {matchingTeams.length === 0 && <p className="empty-panel">No teams found.</p>}
          </div>
        </div>
      )}
    </div>
  )
}
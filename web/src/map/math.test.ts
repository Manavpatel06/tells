import { describe, expect, it } from 'vitest'
import { aimStrokeGeometry, intensityDot, layoutPins, worldToCanvas } from './math'
import type { MapBounds } from '../data/types'

const bounds: MapBounds = { min_x: 0, min_y: 0, max_x: 100, max_y: 200 }

describe('map geometry', () => {
  it('maps world coordinates north-up into the canvas', () => {
    expect(worldToCanvas({ x: 0, y: 200 }, bounds, 100)).toEqual({ x: 25, y: 0 })
    expect(worldToCanvas({ x: 100, y: 0 }, bounds, 100)).toEqual({ x: 75, y: 100 })
    expect(worldToCanvas({ x: 50, y: 100 }, bounds, 100)).toEqual({ x: 50, y: 50 })
  })

  it('scales dot radius and opacity within the specified range', () => {
    expect(intensityDot(0)).toEqual({ radius: 0.5, opacity: 0.18 })
    expect(intensityDot(255)).toEqual({ radius: 2.2, opacity: 0.55 })
    expect(intensityDot(510)).toEqual(intensityDot(255))
  })

  it('lays overlapping ranked pins apart without mutating their input', () => {
    const pins = [
      { id: 'b', x: 10, y: 10, rank: 2 },
      { id: 'a', x: 10, y: 10, rank: 1 },
    ]
    const laidOut = layoutPins(pins, point => point)
    expect(laidOut.map(pin => pin.id)).toEqual(['a', 'b'])
    expect(Math.hypot(laidOut[0].pixel.x - laidOut[1].pixel.x, laidOut[0].pixel.y - laidOut[1].pixel.y)).toBeGreaterThanOrEqual(22)
    expect(pins[0].id).toBe('b')
  })

  it('builds normalized aim stroke geometry with tapered widths', () => {
    expect(aimStrokeGeometry({ x: 10, y: 10 }, { x: 3, y: 4 })).toEqual({
      start: { x: 10, y: 10 },
      end: { x: 46, y: 58 },
      startWidth: 3,
      endWidth: 0.5,
    })
  })
})
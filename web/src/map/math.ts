import type { MapBounds } from '../data/types'

export interface Point {
  x: number
  y: number
}

export interface AimStroke {
  start: Point
  end: Point
  startWidth: number
  endWidth: number
}

export interface PinPoint {
  id: string
  x: number
  y: number
  rank: number
}

export interface LaidOutPin<T extends PinPoint> extends PinPoint {
  value: T
  pixel: Point
}

export function worldToCanvas(point: Point, bounds: MapBounds, size: number): Point {
  const width = bounds.max_x - bounds.min_x
  const height = bounds.max_y - bounds.min_y
  if (width <= 0 || height <= 0 || size <= 0) throw new RangeError('Map bounds and canvas size must be positive.')
  const scale = size / Math.max(width, height)
  return {
    x: (point.x - bounds.min_x) * scale + (size - width * scale) / 2,
    y: (bounds.max_y - point.y) * scale + (size - height * scale) / 2,
  }
}

export function intensityDot(intensity: number): { radius: number; opacity: number } {
  const amount = Math.max(0, Math.min(255, intensity)) / 255
  return { radius: 0.5 + 1.7 * amount, opacity: 0.18 + 0.37 * amount }
}

export function layoutPins<T extends PinPoint>(
  pins: T[],
  project: (point: Point) => Point,
  separation = 22,
): LaidOutPin<T>[] {
  const placed: Point[] = []
  return [...pins]
    .sort((left, right) => left.rank - right.rank)
    .map(pin => {
      const base = project(pin)
      let pixel = base
      let attempt = 0
      while (placed.some(other => Math.hypot(other.x - pixel.x, other.y - pixel.y) < separation) && attempt < 18) {
        const radius = 8 + Math.floor(attempt / 6) * 7
        const angle = (pin.rank * 2.399 + attempt * Math.PI / 3) % (Math.PI * 2)
        pixel = { x: base.x + Math.cos(angle) * radius, y: base.y + Math.sin(angle) * radius }
        attempt += 1
      }
      placed.push(pixel)
      return { ...pin, value: pin, pixel }
    })
}

export function aimStrokeGeometry(origin: Point, aim: Point, length = 60): AimStroke {
  const magnitude = Math.hypot(aim.x, aim.y)
  if (!magnitude || length < 0) throw new RangeError('Aim must have a direction and length cannot be negative.')
  return {
    start: origin,
    end: { x: origin.x + (aim.x / magnitude) * length, y: origin.y + (aim.y / magnitude) * length },
    startWidth: 3,
    endWidth: 0.5,
  }
}
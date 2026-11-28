import { useEffect, useMemo, useRef, useState } from 'react'
import type { MouseEvent } from 'react'
import type { Habit, MapData, OperatorSpot, Side, View } from '../data/types'
import { countLabel } from '../data/format'
import { aimStrokeGeometry, intensityDot, layoutPins, worldToCanvas } from './math'
import type { Point } from './math'

interface BoardMapProps {
  map: MapData
  side: Side
  view: View
  habits: Habit[]
  operatorSpots: OperatorSpot[]
  selectedHabit: string | null
  hoveredHabit: string | null
  pinLimit?: number
  onSelectHabit: (id: string) => void
  onHoverHabit: (id: string | null) => void
}

interface HabitPin {
  id: string
  x: number
  y: number
  rank: number
  habit: Habit
}

function toBounds(bounds: MapData['bounds']) {
  if (!bounds) return null
  return { min_x: bounds[0], min_y: bounds[1], max_x: bounds[2], max_y: bounds[3] }
}

function taperedLine(context: CanvasRenderingContext2D, start: Point, end: Point, startWidth: number, endWidth: number, color: string) {
  const length = Math.hypot(end.x - start.x, end.y - start.y)
  if (!length) return
  const perpendicular = { x: -(end.y - start.y) / length, y: (end.x - start.x) / length }
  context.beginPath()
  context.moveTo(start.x + perpendicular.x * startWidth / 2, start.y + perpendicular.y * startWidth / 2)
  context.lineTo(end.x + perpendicular.x * endWidth / 2, end.y + perpendicular.y * endWidth / 2)
  context.lineTo(end.x - perpendicular.x * endWidth / 2, end.y - perpendicular.y * endWidth / 2)
  context.lineTo(start.x - perpendicular.x * startWidth / 2, start.y - perpendicular.y * startWidth / 2)
  context.closePath()
  context.fillStyle = color
  context.fill()
}

export function habitId(habit: Habit, index: number): string {
  return `${habit.agent}:${habit.ability}:${habit.x}:${habit.y}:${index}`
}

export function BoardMap({
  map,
  side,
  view,
  habits,
  operatorSpots,
  selectedHabit,
  hoveredHabit,
  pinLimit = 10,
  onSelectHabit,
  onHoverHabit,
}: BoardMapProps) {
  const frameRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const pinPositions = useRef<Array<{ id: string; point: Point }>>([])
  const [size, setSize] = useState(640)
  const bounds = useMemo(() => toBounds(map.bounds), [map.bounds])
  const pins = useMemo<HabitPin[]>(
    () => habits
      .map((habit, index) => ({ id: habitId(habit, index), x: habit.x, y: habit.y, rank: index + 1, habit }))
      .filter(pin => pin.rank <= pinLimit || pin.id === selectedHabit || pin.id === hoveredHabit),
    [habits, hoveredHabit, pinLimit, selectedHabit],
  )

  useEffect(() => {
    const element = frameRef.current
    if (!element) return
    const observer = new ResizeObserver(entries => {
      const width = Math.floor(entries[0]?.contentRect.width ?? 0)
      if (width > 0) setSize(width)
    })
    observer.observe(element)
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    const canvas = canvasRef.current
    const context = canvas?.getContext('2d')
    if (!canvas || !context || !bounds || size <= 0) return
    const ratio = window.devicePixelRatio || 1
    canvas.width = Math.round(size * ratio)
    canvas.height = Math.round(size * ratio)
    context.setTransform(ratio, 0, 0, ratio, 0, 0)

    const sideColor = side === 'attack' ? '#B23A2E' : '#1E6A86'
    const inkColor = getComputedStyle(canvas).getPropertyValue('--ink').trim()
    const projectedPins = view === 'utility'
      ? layoutPins(pins, point => worldToCanvas(point, bounds, size))
      : []
    pinPositions.current = projectedPins.map(pin => ({ id: pin.id, point: pin.pixel }))
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const start = performance.now()
    let frame = 0

    const render = (now: number) => {
      context.clearRect(0, 0, size, size)
      context.fillStyle = '#F7F9FA'
      context.fillRect(0, 0, size, size)

      const footprint = map.footprint
      for (let row = 0; row < footprint.height; row += 1) {
        for (let column = 0; column < footprint.width; column += 1) {
          const value = footprint.intensity[row * footprint.width + column] ?? 0
          if (value <= 0) continue
          const dot = intensityDot(value)
          const point = worldToCanvas({
            x: bounds.min_x + ((column + 0.5) / footprint.width) * (bounds.max_x - bounds.min_x),
            y: bounds.max_y - ((row + 0.5) / footprint.height) * (bounds.max_y - bounds.min_y),
          }, bounds, size)
          context.beginPath()
          context.arc(point.x, point.y, dot.radius, 0, Math.PI * 2)
          context.fillStyle = inkColor
          context.globalAlpha = dot.opacity
          context.fill()
          context.globalAlpha = 1
        }
      }

      for (const site of map.sites) {
        const point = worldToCanvas(site, bounds, size)
        context.beginPath()
        context.arc(point.x, point.y, 14, 0, Math.PI * 2)
        context.strokeStyle = 'rgba(28, 39, 51, 0.4)'
        context.lineWidth = 1
        context.stroke()
        context.fillStyle = '#1C2733'
        context.font = '500 13px "Archivo Variable", Archivo, sans-serif'
        context.textAlign = 'left'
        context.textBaseline = 'middle'
        context.fillText(site.site, point.x + 19, point.y)
      }

      context.strokeStyle = '#1C2733'
      context.fillStyle = '#1C2733'
      context.lineWidth = 1.5
      context.beginPath()
      context.moveTo(20, 42)
      context.lineTo(20, 21)
      context.lineTo(16, 27)
      context.moveTo(20, 21)
      context.lineTo(24, 27)
      context.stroke()
      context.font = '600 12px "Archivo Variable", Archivo, sans-serif'
      context.textAlign = 'center'
      context.textBaseline = 'top'
      context.fillText('N', 20, 5)

      if (view === 'utility') {
        const elapsed = now - start
        for (const pin of projectedPins) {
          const progress = reducedMotion ? 1 : Math.max(0, Math.min(1, (elapsed - (pin.rank - 1) * 40) / 160))
          if (progress <= 0) continue
          const selected = pin.id === selectedHabit || pin.id === hoveredHabit
          const center = pin.pixel
          const aim = { x: pin.value.habit.aim[0], y: -pin.value.habit.aim[1] }
          const stroke = aimStrokeGeometry(center, aim, 60 * progress)
          if (selected) {
            context.beginPath()
            context.arc(center.x, center.y, 13, 0, Math.PI * 2)
            context.fillStyle = 'rgba(241, 207, 63, 0.65)'
            context.fill()
          }
          const opacity = pin.value.habit.occasional ? 0.45 : 1
          taperedLine(context, stroke.start, stroke.end, stroke.startWidth, stroke.endWidth, `${sideColor}${Math.round(opacity * 255).toString(16).padStart(2, '0')}`)
          context.beginPath()
          context.arc(center.x, center.y, 9, 0, Math.PI * 2)
          context.fillStyle = `${sideColor}${Math.round(opacity * 255).toString(16).padStart(2, '0')}`
          context.fill()
          context.fillStyle = '#F7F9FA'
          context.font = '600 11px "Archivo Variable", Archivo, sans-serif'
          context.textAlign = 'center'
          context.textBaseline = 'middle'
          context.fillText(String(pin.rank), center.x, center.y + 0.5)
        }
      }

      if (view === 'operator') {
        for (const spot of operatorSpots) {
          const point = worldToCanvas(spot, bounds, size)
          const radius = Math.min(20, 6 + Math.sqrt(spot.kills) * 2)
          context.beginPath()
          context.arc(point.x, point.y, radius, 0, Math.PI * 2)
          context.strokeStyle = sideColor
          context.lineWidth = 2
          context.stroke()
          context.fillStyle = '#1C2733'
          context.font = '600 12px "Archivo Variable", Archivo, sans-serif'
          context.textAlign = 'center'
          context.textBaseline = 'middle'
          context.fillText(String(spot.kills), point.x, point.y)
        }
      }
      if (!reducedMotion && view === 'utility' && now - start < (pins.length - 1) * 40 + 160) {
        frame = requestAnimationFrame(render)
      }
    }
    frame = requestAnimationFrame(render)
    return () => cancelAnimationFrame(frame)
  }, [bounds, hoveredHabit, map, operatorSpots, pins, selectedHabit, side, size, view])

  const findPin = (event: MouseEvent<HTMLCanvasElement>): string | null => {
    const rectangle = event.currentTarget.getBoundingClientRect()
    const x = event.clientX - rectangle.left
    const y = event.clientY - rectangle.top
    const hit = [...pinPositions.current].reverse().find(pin => Math.hypot(pin.point.x - x, pin.point.y - y) <= 14)
    return hit?.id ?? null
  }

  return (
    <figure className="map-figure">
      <div className="map-frame" ref={frameRef}>
        <canvas
          ref={canvasRef}
          role="img"
          aria-label={`${map.name} ${side} ${view} map, north is up`}
          onMouseMove={event => onHoverHabit(findPin(event))}
          onMouseLeave={() => onHoverHabit(null)}
          onClick={event => {
            const pin = findPin(event)
            if (pin) onSelectHabit(pin)
          }}
        />
      </div>
      <figcaption className="map-caption">
        <span>Player footprint</span>
        {view === 'utility' && <span>Top {Math.min(pinLimit, habits.length)} of {countLabel(habits.length, 'utility habit')}</span>}
        {view === 'operator' && <span>{operatorSpots.length ? 'Op spots are shown for this map only' : 'No Op spots on this map'}</span>}
      </figcaption>
    </figure>
  )
}
import { useRef, useState, type CSSProperties, type PointerEvent } from 'react'
import FoodImage from './FoodImage'

export type TablePlate = { id: string | number; name: string; photo?: string | null }
const wrap = (index: number, size: number) => ((index % size) + size) % size

export default function DinnerTable({ plates, turn, setTurn }: {
  plates: TablePlate[]
  turn: number
  setTurn: (turn: number) => void
}) {
  const stage = useRef<HTMLDivElement>(null)
  const gesture = useRef<{ id: number; x: number; width: number; degrees: number; moved: boolean } | null>(null)
  const suppressClick = useRef(false)
  const [dragging, setDragging] = useState(false)
  const step = 360 / plates.length
  const selected = wrap(turn, plates.length)

  function start(event: PointerEvent<HTMLDivElement>) {
    if (!event.isPrimary || event.button !== 0 || plates.length < 2) return
    suppressClick.current = false
    gesture.current = { id: event.pointerId, x: event.clientX, width: event.currentTarget.clientWidth, degrees: 0, moved: false }
  }

  function move(event: PointerEvent<HTMLDivElement>) {
    const drag = gesture.current
    if (!drag || drag.id !== event.pointerId) return
    const dx = event.clientX - drag.x
    if (!drag.moved && Math.abs(dx) < 8) return
    if (!drag.moved) {
      drag.moved = true
      suppressClick.current = true
      event.currentTarget.setPointerCapture(event.pointerId)
      setDragging(true)
    }
    drag.degrees = dx * 225 / Math.max(1, drag.width)
    stage.current?.style.setProperty('--plate-drag', `${drag.degrees}deg`)
  }

  function end(event: PointerEvent<HTMLDivElement>, cancel = false) {
    const drag = gesture.current
    if (!drag || drag.id !== event.pointerId) return
    gesture.current = null
    if (drag.moved && !cancel) setTurn(turn + Math.round(-drag.degrees / step))
    setDragging(false)
    // React commits the snapped position before the next paint.
    stage.current?.style.removeProperty('--plate-drag')
  }

  return (
    <div ref={stage} className={`fr-orbit-stage ${dragging ? 'is-dragging' : ''}`}
      style={{ '--orbit-turn': `${-turn * step}deg` } as CSSProperties}
      onPointerDown={start} onPointerMove={move} onPointerUp={end}
      onPointerCancel={event => end(event, true)}
      onLostPointerCapture={event => end(event, true)}
      onPointerLeave={event => { if (!gesture.current?.moved) end(event, true) }}
      onClickCapture={event => { if (event.detail && suppressClick.current) { event.stopPropagation(); suppressClick.current = false } }}>
      <div className="fr-orbit-wood" aria-hidden="true" />
      <div className="fr-orbit-rotor">
        {plates.map((plate, index) => {
          const radians = index * step * Math.PI / 180
          return (
            <div key={plate.id} className="fr-orbit-slot" style={{
              left: `${50 + 34 * Math.sin(radians)}%`, top: `${50 - 34 * Math.cos(radians)}%`,
            }}>
              <button type="button" className="fr-orbit-plate" aria-label={plate.name} aria-pressed={selected === index}
                onKeyDown={event => {
                  if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return
                  event.preventDefault()
                  setTurn(turn + (event.key === 'ArrowRight' ? 1 : -1))
                }}
                onClick={() => {
                  const delta = wrap(index - selected, plates.length)
                  setTurn(turn + (delta > plates.length / 2 ? delta - plates.length : delta))
                }}>
                <FoodImage src={plate.photo} dishName={plate.name} widthHint={selected === index ? 720 : 240} previewWidth={240} width="240" height="240" alt="" draggable={false} loading={index < 3 ? 'eager' : 'lazy'} />
              </button>
            </div>
          )
        })}
      </div>
      <div className="fr-orbit-centre" aria-hidden="true">
        <span>Food</span><i>Rush</i>
      </div>
    </div>
  )
}

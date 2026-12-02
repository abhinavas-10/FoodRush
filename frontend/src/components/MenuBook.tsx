import { useEffect, useRef, useState } from 'react'
import { ArrowLeft, ArrowRight, BookOpen } from 'lucide-react'
import type { MenuFood } from '../lib/api'
import DishCard from './DishCard'
import FoodImage, { editorialDishImage } from './FoodImage'

export default function MenuBook({ grouped, current, onChapter, restaurantName, photo, closed, deepLink }: {
  grouped: Map<string, MenuFood[]>
  current: string
  onChapter: (chapter: string) => void
  restaurantName: string
  photo: string
  closed: boolean
  deepLink: boolean
}) {
  const chapters = [...grouped.keys()]
  const index = chapters.indexOf(current)
  const [open, setOpen] = useState(deepLink)
  const [flipped, setFlipped] = useState<{ id: number; reverse: boolean } | null>(null)
  const frame = useRef<HTMLDivElement>(null)
  const coverButton = useRef<HTMLButtonElement>(null)
  const selectedChapter = useRef<HTMLButtonElement>(null)
  const chapterPhoto = grouped.get(current)?.find(dish => {
    const image = editorialDishImage(dish.image_url, dish.name)
    return image && !image.startsWith('/images/demo/')
  })

  useEffect(() => {
    if (deepLink) setOpen(true)
    const target = frame.current
    if (!target || open || deepLink || !('IntersectionObserver' in window)) return
    const observer = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting && document.activeElement !== coverButton.current) {
        setOpen(true)
        observer.disconnect()
      }
    }, { rootMargin: '0px 0px -28% 0px', threshold: 0.15 })
    observer.observe(target)
    return () => observer.disconnect()
  }, [deepLink, open])

  function turn(next: number) {
    if (next < 0 || next >= chapters.length || next === index) return
    setFlipped(previous => ({ id: (previous?.id ?? 0) + 1, reverse: next < index }))
    onChapter(chapters[next])
    setOpen(true)
  }

  return (
    <>
      <nav className="fr-filters fr-chapters" aria-label="Menu chapters">
        {chapters.map((chapter, position) => (
          <button ref={index === position ? selectedChapter : null} type="button" aria-pressed={index === position} key={chapter}
            onClick={() => { if (position === index) setOpen(true); else turn(position) }}>{chapter}</button>
        ))}
      </nav>
      <div ref={frame} className={`fr-physical-book ${open ? 'is-open' : ''}`}>
        <section className="fr-menu-spread" aria-labelledby="fr-current-chapter" inert={!open}>
          <div className="fr-menu-cover">
            <FoodImage src={chapterPhoto?.image_url || photo} dishName={chapterPhoto?.name}
              widthHint={720} width="720" height="850" loading="lazy" alt="" />
            <div><BookOpen size={24} /><span>Chapter {index + 1} of {chapters.length}</span><h2 id="fr-current-chapter">{current}</h2></div>
          </div>
          <div className="fr-menu-leaf">
            {grouped.get(current)?.map(dish => <DishCard key={dish.id} dish={dish} disabled={closed} />)}
          </div>
        </section>
        <div className="fr-leather-cover" inert={open}>
          <div><BookOpen size={30} aria-hidden="true" /><p>{restaurantName}</p>
            <button type="button" ref={coverButton} onClick={() => {
              setOpen(true)
              selectedChapter.current?.focus({ preventScroll: true })
            }}>Open the menu <ArrowRight size={18} /></button>
          </div>
        </div>
        {flipped && <div aria-hidden="true" key={flipped.id}
          className={`fr-turning-leaf ${flipped.reverse ? 'is-reverse' : ''}`} />}
      </div>
      <div className="fr-slider-controls fr-chapter-controls">
        <button type="button" aria-label="Previous chapter" disabled={index <= 0} onClick={() => turn(index - 1)}><ArrowLeft size={19} /></button>
        <span aria-live="polite">{current} · {index + 1} / {chapters.length}</span>
        <button type="button" aria-label="Next chapter" disabled={index >= chapters.length - 1} onClick={() => turn(index + 1)}><ArrowRight size={19} /></button>
      </div>
    </>
  )
}

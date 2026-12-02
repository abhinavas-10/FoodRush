import { useEffect, useRef, useState, type ReactNode } from 'react'
import { ArrowUpRight } from 'lucide-react'
import FoodImage from './FoodImage'

export function CuisineStrips({ cuisines, onBrowse }: {
  cuisines: { cuisine: string; image_url: string }[]
  onBrowse: (cuisine: string) => void
}) {
  const [expanded, setExpanded] = useState('')
  const [scrolled, setScrolled] = useState('')
  const strips = useRef<HTMLDivElement>(null)
  const active = expanded || scrolled || cuisines[0]?.cuisine
  const names = cuisines.map(item => item.cuisine).join('|')

  useEffect(() => {
    if (!strips.current || expanded || !('IntersectionObserver' in window)) return
    const observer = new IntersectionObserver(entries => {
      if (!window.matchMedia('(max-width: 680px) and (prefers-reduced-motion: no-preference)').matches) return
      const centred = entries.find(entry => entry.isIntersecting)
      const label = (centred?.target as HTMLElement | undefined)?.dataset.cuisine
      if (label) setScrolled(label)
    }, { rootMargin: '-38% 0px -50% 0px' })
    strips.current.querySelectorAll('[data-cuisine]').forEach(button => observer.observe(button))
    return () => observer.disconnect()
  }, [expanded, names])

  return (
    <>
      <div ref={strips} className="fr-photo-strips" aria-label="Cuisine photo strips">
        {cuisines.map(item => (
          <button type="button" key={item.cuisine} data-cuisine={item.cuisine} aria-pressed={active === item.cuisine}
            className={active === item.cuisine ? 'is-expanded' : ''}
            onPointerEnter={event => { if (event.pointerType === 'mouse') setExpanded(item.cuisine) }}
            onClick={() => setExpanded(item.cuisine)}>
            <FoodImage src={item.image_url} widthHint={540} width="540" height="440" alt="" loading="lazy" />
            <span>{item.cuisine}</span>
          </button>
        ))}
      </div>
      {active && <button type="button" className="fr-text-link fr-strip-action" onClick={() => onBrowse(active)}>
        Browse {active} restaurants <ArrowUpRight size={17} />
      </button>}
    </>
  )
}

export function CategoryRibbon() {
  return (
    <svg className="fr-category-ribbon" viewBox="0 0 1010 92" aria-hidden="true">
      <defs><path id="fr-ribbon-curve" d="M 12 61 Q 147 8 275 38 T 536 42 T 799 44 T 1008 37" /></defs>
      <use className="fr-ribbon-band" href="#fr-ribbon-curve" />
      <use className="fr-ribbon-stitch" href="#fr-ribbon-curve" />
      <text><textPath href="#fr-ribbon-curve" startOffset="50%" textAnchor="middle">FROM THE GRILL ✦ FRESH FROM THE WOK ✦ STRAIGHT FROM THE OVEN</textPath></text>
    </svg>
  )
}

export function FeaturedReel({ children, count }: { children: ReactNode; count: number }) {
  const section = useRef<HTMLDivElement>(null)
  const rail = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const root = section.current
    const track = rail.current
    if (!root || !track || count < 2 || !('IntersectionObserver' in window) || !('ResizeObserver' in window)) return
    const media = window.matchMedia('(min-width: 960px) and (prefers-reduced-motion: no-preference)')
    let visible = false
    let distance = 0
    let start = 0
    let frame = 0
    let listening = false
    const render = () => {
      frame = 0
      if (!visible || !media.matches || track.contains(document.activeElement)) return
      track.scrollLeft = Math.min(distance, Math.max(0, window.scrollY - start))
    }
    const schedule = () => { if (!frame) frame = requestAnimationFrame(render) }
    const measure = () => {
      distance = media.matches ? Math.max(0, track.scrollWidth - track.clientWidth) : 0
      root.style.setProperty('--fr-reel-travel', `${distance}px`)
      start = root.getBoundingClientRect().top + window.scrollY - 96
      if (visible) schedule()
    }
    const intersection = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting
      if (visible && !listening) {
        measure()
        window.addEventListener('scroll', schedule, { passive: true })
        listening = true
      } else if (!visible && listening) {
        window.removeEventListener('scroll', schedule)
        listening = false
      }
    })
    const resize = new ResizeObserver(measure)
    resize.observe(track)
    resize.observe(document.body)
    intersection.observe(root)
    media.addEventListener('change', measure)
    measure()
    return () => {
      intersection.disconnect()
      resize.disconnect()
      media.removeEventListener('change', measure)
      window.removeEventListener('scroll', schedule)
      cancelAnimationFrame(frame)
      root.style.removeProperty('--fr-reel-travel')
    }
  }, [count])

  return <div ref={section} className="fr-featured-runway">
    <div className="fr-featured-pin">
      <div ref={rail} className="fr-featured-track" role="region" aria-label="Featured dishes" tabIndex={0}>{children}</div>
    </div>
  </div>
}

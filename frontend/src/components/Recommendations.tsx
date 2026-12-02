import { useEffect, useState } from 'react'
import { ArrowRight, Sparkles } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { apiRequest } from '../lib/api'
import { rupees } from './DishCard'
import FoodImage from './FoodImage'
import { CategoryRibbon, FeaturedReel } from './MarketInteractions'

type Food = { id: number; name: string; image_url: string; price: string; restaurant: string; restaurant_slug: string; cuisine: string }
type Place = { id: number; name: string; slug: string; image_url: string; cuisine: string; rating: string }
type Sections = {
  recommended_for_you: Food[]
  based_on_previous_orders: Food[]
  trending_near_you: Food[]
  similar_dishes: Food[]
  popular_restaurants: Place[]
  budget_friendly: Food[]
}
const headings: Record<keyof Sections, string> = {
  trending_near_you: 'Popular dishes',
  recommended_for_you: 'Recommended for you',
  based_on_previous_orders: 'A familiar favourite',
  similar_dishes: 'You might also like',
  popular_restaurants: 'Popular restaurants',
  budget_friendly: 'Good food under ₹200',
}
const keys = Object.keys(headings) as (keyof Sections)[]

function RecommendationCard({ item }: { item: Food | Place }) {
  const place = 'slug' in item
  const target = place ? `/restaurants/${item.slug}` : `/restaurants/${item.restaurant_slug}#dish-${item.id}`
  return (
    <article className="recommendation-card">
      <Link to={target} aria-label={`View ${item.name}`}>
        <FoodImage src={item.image_url} widthHint={480} alt="" width="480" height="320" loading="lazy" />
      </Link>
      <div>
        <small>{place ? `${item.cuisine} · ★ ${item.rating}` : `${item.restaurant} · ${item.cuisine}`}</small>
        <h3>{item.name}</h3>
        {!place && <b>{rupees.format(Number(item.price))}</b>}
        <Link aria-label={`Open ${item.name}`} to={target}><ArrowRight size={16} /></Link>
      </div>
    </article>
  )
}

export default function Recommendations() {
  const { user } = useAuth()
  const [sections, setSections] = useState<Sections | null>()
  useEffect(() => {
    const controller = new AbortController()
    setSections(undefined)
    apiRequest<Sections>('/recommendations/?limit=8', { signal: controller.signal })
      .then(data => { if (!controller.signal.aborted) setSections(data) })
      .catch(() => { if (!controller.signal.aborted) setSections(null) })
    return () => controller.abort()
  }, [user?.id])

  if (!sections && sections !== undefined) return null
  return (
    <div className="recommendation-sections wrap">
      {keys.map(key => {
        const rows = sections?.[key]
        if (sections && !rows?.length) return null
        return (
          <section className="recommendations" aria-labelledby={`recommendation-${key}`} key={key}>
            <div className="section-head"><div>
              <small className="eyebrow"><Sparkles size={13} /> FoodRush picks</small>
              <h2 id={`recommendation-${key}`}>{headings[key]}<em>.</em></h2>
              {key === 'recommended_for_you' && <p>Ranked from available menus and delivered order activity.</p>}
            </div></div>
            {key === 'trending_near_you' && rows ? <>
              <CategoryRibbon />
              <FeaturedReel count={rows.length}>{rows.map(item => <RecommendationCard key={item.id} item={item} />)}</FeaturedReel>
            </> : <div className="recommendation-grid">
              {rows ? rows.slice(0, 4).map(item => <RecommendationCard key={item.id} item={item} />)
                : Array.from({ length: 4 }, (_, i) => <div className="skeleton" key={i} />)}
            </div>}
          </section>
        )
      })}
    </div>
  )
}

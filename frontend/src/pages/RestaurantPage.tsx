import { useEffect, useRef, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { ArrowLeft, ArrowRight, UtensilsCrossed } from 'lucide-react'
import { apiRequest, type MenuFood } from '../lib/api'
import FoodImage from '../components/FoodImage'
import MenuBook from '../components/MenuBook'
import StorefrontHeader from '../components/StorefrontHeader'
import type { Restaurant } from '../types'
import { useAuth } from '../auth/AuthContext'

type Detail = Restaurant & { menu: MenuFood[] }

export default function RestaurantPage() {
  const { slug = '' } = useParams()
  const { hash } = useLocation()
  const { user } = useAuth()
  const viewedKey = useRef('')
  const [detail, setDetail] = useState<Detail | null>(null)
  const [error, setError] = useState('')
  const [chapter, setChapter] = useState('')
  const [retry, setRetry] = useState(0)
  const restaurant = detail?.slug === slug ? detail : null
  const target = restaurant?.menu.find(dish => hash === `#dish-${dish.id}`)
  const grouped = new Map<string, MenuFood[]>()
  for (const dish of restaurant?.menu ?? []) {
    const category = grouped.get(dish.category)
    if (category) category.push(dish)
    else grouped.set(dish.category, [dish])
  }
  const chapters = [...grouped.keys()]
  const current = chapters.includes(chapter) ? chapter : target?.category ?? chapters[0]

  useEffect(() => {
    setError('')
    setChapter('')
    if (!hash) window.scrollTo(0, 0)
  }, [slug, hash])

  useEffect(() => {
    const controller = new AbortController()
    setError('')
    apiRequest<Detail>(`/restaurants/${encodeURIComponent(slug)}/`, { signal: controller.signal }, false)
      .then(result => { if (!controller.signal.aborted) setDetail(result) })
      .catch(reason => { if (!controller.signal.aborted) setError(reason instanceof Error ? reason.message : 'Could not load this menu.') })
    return () => controller.abort()
  }, [slug, retry])

  useEffect(() => {
    if (!target) return
    const frame = requestAnimationFrame(() => document.getElementById(`dish-${target.id}`)?.scrollIntoView())
    return () => cancelAnimationFrame(frame)
  }, [target])

  useEffect(() => {
    if (user?.role !== 'customer' || !restaurant?.menu.length) return
    const key = `${user.id}:${restaurant.id}`
    if (viewedKey.current === key) return
    viewedKey.current = key
    void apiRequest('/customer/viewed-items/', {
      method: 'POST',
      body: JSON.stringify({ item_ids: restaurant.menu.map(dish => dish.id) }),
    }).catch(() => {})
  }, [user, restaurant])

  return (
    <>
      <StorefrontHeader />
      {!restaurant ? (
        <main className="page-state">
          {error ? <><h1>We couldn’t load that menu.</h1><p role="alert">{error}</p><button type="button" onClick={() => setRetry(value => value + 1)}>Retry</button><Link to="/#discover">Back to restaurants</Link></>
            : <><div className="page-spinner" /><p role="status">Opening the menu…</p></>}
        </main>
      ) : (
        <main className="restaurant-page fr-shop-page fr-container">
          <Link className="back-link" to="/#discover"><ArrowLeft size={17} /> All restaurants</Link>
          <section className="restaurant-hero">
            <div className="fr-menu-hero-copy">
              <span className="fr-kicker">{restaurant.cuisine}</span>
              <h1>{restaurant.name}</h1><p>{restaurant.description}</p>
              <div className="restaurant-facts">
                <span>★ {restaurant.rating}</span><span>{restaurant.delivery_minutes} min</span>
                <span>₹{restaurant.delivery_fee} delivery</span><span>{restaurant.is_open === false ? 'Currently closed' : 'Open now'}</span>
              </div>
            </div>
            <div className="fr-menu-hero-image">
              <FoodImage src={restaurant.image_url} restaurantSlug={restaurant.slug} widthHint={1100} width="1100" height="620" fetchPriority="high" alt={`Food from ${restaurant.name}`} />
            </div>
          </section>
          <div className="menu-heading"><h2>The menu book.</h2><Link className="fr-bag" to="/cart">View cart <ArrowRight size={16} /></Link></div>
          {current ? <MenuBook key={slug} grouped={grouped} current={current} onChapter={setChapter}
            restaurantName={restaurant.name} photo={restaurant.image_url} closed={restaurant.is_open === false} deepLink={Boolean(target)} /> : <div className="empty"><UtensilsCrossed /><h3>No dishes are available right now.</h3></div>}
        </main>
      )}
    </>
  )
}

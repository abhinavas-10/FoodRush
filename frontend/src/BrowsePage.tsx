import { useEffect, useMemo, useState } from 'react'
import { ArrowRight, ArrowUpRight, Clock3, Heart, Search, Star } from 'lucide-react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from './auth/AuthContext'
import FoodImage, { demoRestaurantImage } from './components/FoodImage'
import StorefrontHeader from './components/StorefrontHeader'
import Recommendations from './components/Recommendations'
import { CuisineStrips } from './components/MarketInteractions'
import DiningExperience, { KitchenAndOffers } from './components/DiningExperience'
import SmartSearchResults from './components/SmartSearchResults'
import { apiRequest, getRestaurants } from './lib/api'
import type { Restaurant } from './types'

const editorialCuisines = [
  { cuisine: 'Indian', image_url: 'https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=360' },
  { cuisine: 'Italian', image_url: 'https://images.unsplash.com/photo-1579751626657-72bc17010498?w=360' },
  { cuisine: 'Burgers', image_url: '/images/foodrush-burger.jpg' },
  { cuisine: 'Japanese', image_url: 'https://images.unsplash.com/photo-1579871494447-9811cf80d66c?w=360' },
  { cuisine: 'South Indian', image_url: 'https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=360' },
  { cuisine: 'Healthy', image_url: 'https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=360' },
]

export default function BrowsePage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [filtered, setFiltered] = useState<Restaurant[]>([])
  const [catalog, setCatalog] = useState<Restaurant[]>([])
  const [catalogLoading, setCatalogLoading] = useState(true)
  const [catalogError, setCatalogError] = useState(false)
  const [cuisine, setCuisine] = useState('All')
  const [search, setSearch] = useState('')
  const [filterLoading, setFilterLoading] = useState(true)
  const [filterError, setFilterError] = useState(false)
  const loading = cuisine === 'All' ? catalogLoading : filterLoading
  const apiDown = cuisine === 'All' ? catalogError : filterError
  const restaurants = cuisine === 'All' ? catalog : filtered
  const [saved, setSaved] = useState<string[]>([])
  const [favoriteError, setFavoriteError] = useState('')
  const [retry, setRetry] = useState(0)
  const location = useLocation()
  const { hash } = location

  useEffect(() => {
    const campaignQuery = new URLSearchParams(location.search).get('q')
    setSearch(campaignQuery ?? '')
    if (!hash) window.scrollTo(0, 0)
    if (!hash) return
    const target = requestAnimationFrame(() => document.getElementById(hash.slice(1))?.scrollIntoView())
    return () => cancelAnimationFrame(target)
  }, [location.key, location.search, hash])

  useEffect(() => {
    let active = true
    setCatalogLoading(true)
    setCatalogError(false)
    getRestaurants('', 'All')
      .then(data => { if (active) setCatalog(data) })
      .catch(() => { if (active) setCatalogError(true) })
      .finally(() => { if (active) setCatalogLoading(false) })
    return () => { active = false }
  }, [retry])

  useEffect(() => {
    if (cuisine === 'All') return
    let active = true
    setFilterLoading(true)
    setFilterError(false)
    const timer = window.setTimeout(async () => {
      try {
        const data = await getRestaurants('', cuisine)
        if (active) setFiltered(data)
      } catch {
        if (active) setFilterError(true)
      } finally {
        if (active) setFilterLoading(false)
      }
    }, 180)
    return () => { active = false; window.clearTimeout(timer) }
  }, [cuisine, retry])

  useEffect(() => {
    let active = true
    if (user?.role === 'customer') {
      apiRequest<{ restaurants: { restaurant__slug: string }[] }>('/customer/favorites/')
        .then(data => { if (active) setSaved(data.restaurants.map(item => item.restaurant__slug)) })
        .catch(() => { /* Discovery remains usable if optional favorites are unavailable. */ })
    } else setSaved([])
    return () => { active = false }
  }, [user])

  async function toggleFavorite(restaurant: Restaurant) {
    setFavoriteError('')
    if (!user) { navigate('/login'); return }
    if (user.role !== 'customer') { setFavoriteError('Favorites are available to customer accounts.'); return }
    const exists = saved.includes(restaurant.slug)
    try {
      await apiRequest(`/customer/favorites/${exists ? `?kind=restaurant&id=${restaurant.id}` : ''}`, {
        method: exists ? 'DELETE' : 'POST',
        ...(exists ? {} : { body: JSON.stringify({ kind: 'restaurant', id: restaurant.id }) }),
      })
      setSaved(current => exists ? current.filter(slug => slug !== restaurant.slug) : [...current, restaurant.slug])
    } catch (error) {
      setFavoriteError(error instanceof Error ? error.message : 'Could not update favorites')
    }
  }

  const visible = useMemo(() => restaurants.filter(restaurant =>
    (cuisine === 'All' || restaurant.cuisine.toLowerCase() === cuisine.toLowerCase()) &&
    `${restaurant.name} ${restaurant.cuisine} ${restaurant.description}`.toLowerCase().includes(search.toLowerCase()),
  ), [restaurants, cuisine, search])
  const cuisineCards = [...new Map([...editorialCuisines, ...catalog.map(restaurant => ({ ...restaurant, image_url: demoRestaurantImage(restaurant.image_url, restaurant.slug) }))].map(restaurant => [restaurant.cuisine, restaurant])).values()]
  const cuisineChoices = [...new Set(['All', ...cuisineCards.map(restaurant => restaurant.cuisine)])]

  function chooseCuisine(name: string) {
    setCuisine(name)
    setSearch('')
    document.getElementById('discover')?.scrollIntoView()
  }

  return (
    <div className="fr-storefront">
      <StorefrontHeader />
      <main>
        <DiningExperience restaurants={catalog} catalogLoading={catalogLoading} results={
          search.trim().length >= 2 && <div id="fr-search-results"><SmartSearchResults query={search} /></div>
        }>
          <form className="fr-search" onSubmit={event => {
            event.preventDefault()
            document.getElementById(search.trim().length >= 2 ? 'fr-search-results' : 'discover')?.scrollIntoView()
          }}>
            <Search size={20} aria-hidden="true" />
            <input aria-label="Search restaurants or dishes" placeholder="Find a dish or kitchen" value={search} onChange={event => setSearch(event.target.value)} />
            <button type="submit" aria-label="Show search results"><ArrowRight size={20} /></button>
          </form>
        </DiningExperience>

        <section className="fr-container fr-section" id="categories" aria-labelledby="fr-cuisine-title">
          <div className="fr-section-heading">
            <div><span className="fr-kicker">Explore cuisines</span><h2 id="fr-cuisine-title">Follow your craving.</h2></div>
            <button type="button" className="fr-text-link" onClick={() => chooseCuisine('All')}>All restaurants <ArrowUpRight size={17} /></button>
          </div>
          <CuisineStrips cuisines={cuisineCards} onBrowse={chooseCuisine} />
        </section>

        <section className="fr-discovery-band" id="discover" aria-labelledby="fr-discover-title">
          <div className="fr-container fr-section">
            <div className="fr-section-heading">
              <div><span className="fr-kicker">Find a local kitchen</span><h2 id="fr-discover-title">Restaurants to explore.</h2></div>
              <small className="fr-result-count" aria-live="polite">{loading ? 'Loading restaurants…' : `${visible.length} ${visible.length === 1 ? 'restaurant' : 'restaurants'}`}</small>
            </div>
            <div className="fr-filters" aria-label="Filter restaurants by cuisine">
              {cuisineChoices.map(name => <button type="button" key={name} onClick={() => setCuisine(name)} aria-pressed={cuisine === name}>{name}</button>)}
            </div>
            {favoriteError && <div className="form-error" role="alert">{favoriteError}</div>}
            {apiDown && <div className="fr-preview" role="alert">Could not load restaurants. <button type="button" onClick={() => setRetry(value => value + 1)}>Retry</button></div>}
            {!apiDown && <div className="fr-restaurant-grid">
              {loading ? Array.from({ length: 6 }, (_, index) => <div className="skeleton fr-card-skeleton" key={index} aria-hidden="true" />) : visible.map(restaurant => (
                <article className="fr-restaurant-card" key={restaurant.id}>
                  <Link className="fr-restaurant-photo" to={`/restaurants/${restaurant.slug}`} aria-label={`View ${restaurant.name} menu`}>
                    <FoodImage src={restaurant.image_url} restaurantSlug={restaurant.slug} widthHint={720} width="720" height="480" loading="lazy" alt="" />
                  </Link>
                  <button type="button" className="fr-favorite" aria-label={`${saved.includes(restaurant.slug) ? 'Remove from' : 'Add to'} favourites: ${restaurant.name}`} aria-pressed={saved.includes(restaurant.slug)} onClick={() => void toggleFavorite(restaurant)}>
                    <Heart size={19} fill={saved.includes(restaurant.slug) ? 'currentColor' : 'none'} />
                  </button>
                  <div className="fr-restaurant-copy">
                    <div className="fr-restaurant-title">
                      <h3><Link to={`/restaurants/${restaurant.slug}`}>{restaurant.name}</Link></h3>
                      <span><Star size={13} aria-hidden="true" fill="currentColor" />{Number(restaurant.rating).toFixed(1)}</span>
                    </div>
                    <p>{restaurant.description}</p>
                    <div className="fr-restaurant-meta"><span>{restaurant.cuisine}</span><span><Clock3 size={15} /> {restaurant.delivery_minutes} min</span><span>₹{Number(restaurant.delivery_fee)} delivery</span></div>
                  </div>
                </article>
              ))}
            </div>}
            {!apiDown && !loading && !visible.length && <div className="empty"><h3>{cuisine === 'All' && !search ? 'No restaurants are available yet.' : 'No restaurants match.'}</h3>{(cuisine !== 'All' || search) && <button type="button" onClick={() => { setCuisine('All'); setSearch('') }}>Clear filters <ArrowRight size={16} /></button>}</div>}
          </div>
        </section>

        <Recommendations />
        <KitchenAndOffers />
      </main>
      <footer className="fr-store-footer">
        <div className="fr-container"><Link to="/" className="fr-wordmark">FoodRush<i>.</i></Link><nav aria-label="Footer navigation"><a href="#categories">Cuisines</a><a href="#discover">Restaurants</a><Link to="/orders">My orders</Link></nav></div>
      </footer>
    </div>
  )
}

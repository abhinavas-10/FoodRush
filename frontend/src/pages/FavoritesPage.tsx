import { useCallback, useEffect, useState } from 'react'
import { ArrowLeft, Heart, RefreshCw, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import FoodImage from '../components/FoodImage'
import { apiRequest } from '../lib/api'

type Favorites = {
  restaurants: { restaurant_id: number; restaurant__name: string; restaurant__slug: string; restaurant__image_url: string }[]
  items: { item_id: number; item__name: string; item__image_url: string }[]
}

export default function FavoritesPage() {
  const [data, setData] = useState<Favorites | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try { setData(await apiRequest<Favorites>('/customer/favorites/')) }
    catch (cause) { setError(cause instanceof Error ? cause.message : 'Your saved places could not load.') }
    finally { setLoading(false) }
  }, [])

  useEffect(() => { void load() }, [load])

  async function remove(kind: 'restaurant' | 'item', id: number) {
    setError('')
    try {
      await apiRequest(`/customer/favorites/?kind=${kind}&id=${id}`, { method: 'DELETE' })
      setData(current => current ? {
        restaurants: kind === 'restaurant' ? current.restaurants.filter(row => row.restaurant_id !== id) : current.restaurants,
        items: kind === 'item' ? current.items.filter(row => row.item_id !== id) : current.items,
      } : current)
    } catch (cause) { setError(cause instanceof Error ? cause.message : 'Could not remove this favorite.') }
  }

  return <main className="favorites-page wrap">
    <Link className="back-link" to="/"><ArrowLeft size={15} /> Discover</Link>
    <div className="page-title"><div><small className="eyebrow">KEPT CLOSE</small><h1>Your favorites.</h1><p>The restaurants and dishes you’ve saved for later.</p></div></div>
    {error && <div className="form-error" role="alert">{error}<button className="text-button" onClick={() => void load()}><RefreshCw size={14} /> Retry</button></div>}
    {loading && <div className="favorites-grid" aria-label="Loading favorites">{Array.from({ length: 3 }, (_, index) => <div className="favorite-skeleton" key={index} />)}</div>}
    {!loading && data && !data.restaurants.length && !data.items.length && <div className="empty"><Heart size={28} /><h2>Nothing saved just yet.</h2><p>Tap the heart on a restaurant to keep it close.</p><Link className="primary-link" to="/">Explore restaurants</Link></div>}
    {!loading && data && <>
      {data.restaurants.length > 0 && <section className="favorite-section"><h2>Restaurants</h2><div className="favorites-grid">{data.restaurants.map(place => <article className="favorite-card" key={place.restaurant_id}><Link to={`/restaurants/${place.restaurant__slug}`}><FoodImage src={place.restaurant__image_url} widthHint={500} width="500" height="320" loading="lazy" alt={`Food from ${place.restaurant__name}`} /><span><strong>{place.restaurant__name}</strong><small>View restaurant menu</small></span></Link><button aria-label={`Remove ${place.restaurant__name} from favorites`} onClick={() => void remove('restaurant', place.restaurant_id)}><Trash2 size={16} /></button></article>)}</div></section>}
      {data.items.length > 0 && <section className="favorite-section"><h2>Dishes</h2><div className="favorites-grid">{data.items.map(item => <article className="favorite-card" key={item.item_id}><div><FoodImage src={item.item__image_url} widthHint={500} width="500" height="320" loading="lazy" alt={item.item__name} /><span><strong>{item.item__name}</strong><small>Saved dish</small></span></div><button aria-label={`Remove ${item.item__name} from favorites`} onClick={() => void remove('item', item.item_id)}><Trash2 size={16} /></button></article>)}</div></section>}
    </>}
  </main>
}

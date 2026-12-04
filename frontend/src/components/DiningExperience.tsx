import { useEffect, useRef, useState, type ReactNode } from 'react'
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUpRight, Flame, ShoppingBag, Ticket } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { apiRequest, type CartData, type MenuFood } from '../lib/api'
import type { Restaurant } from '../types'
import DishCard, { rupees } from './DishCard'
import FoodImage, { editorialDishImage } from './FoodImage'
import DinnerTable from './DinnerTable'

type LiveMenu = Restaurant & { menu: MenuFood[] }
const editorialPlates = [
  { name: 'Classic smash burger', photo: '/images/editorial/burger.jpg', to: '/?q=burger#fr-search-results' },
  { name: 'Butter chicken', photo: '/images/editorial/butter-chicken.jpg', to: '/?q=butter%20chicken#fr-search-results' },
  { name: 'Margherita pizza', photo: '/images/editorial/pizza.jpg', to: '/?q=pizza#fr-search-results' },
  { name: 'Salmon maki', photo: '/images/editorial/sushi.jpg', to: '/?q=sushi#fr-search-results' },
  { name: 'Masala dosa', photo: '/images/editorial/dosa.jpg', to: '/?q=dosa#fr-search-results' },
  { name: 'Chicken dumplings', photo: '/images/editorial/dumplings.jpg', to: '/?q=dumplings#fr-search-results' },
  { name: 'Hakka noodles', photo: '/images/editorial/noodles.jpg', to: '/?q=noodles#fr-search-results' },
  { name: 'Chocolate panna cotta', photo: '/images/editorial/dessert.jpg', to: '/?q=dessert#fr-search-results' },
]
const offers = [
  { title: 'Have a coupon?', body: 'Enter your code at checkout to see the discount before you place the order.', label: 'Go to checkout', to: '/cart' },
  { title: 'A good meal on a budget.', body: 'Browse live menus for dishes under ₹200.', label: 'Find meals under ₹200', to: '/?q=under%20200#fr-search-results' },
  { title: 'A little closer to home.', body: 'Compare delivery fees and arrival times before choosing your kitchen.', label: 'Browse restaurants', to: '/#discover' },
]

export function KitchenAndOffers() {
  const [index, setIndex] = useState(0)
  const offer = offers[index]
  return (
    <>
      <section className="fr-kitchen" aria-labelledby="fr-kitchen-title">
        <FoodImage src="/images/foodrush-kitchen.jpg" width="1440" height="960" loading="lazy" alt="Illustrative scene of a cook working over an open flame" />
        <div className="fr-container fr-kitchen-copy">
          <span className="fr-kicker"><Flame size={18} /> Behind the pass</span>
          <h2 id="fr-kitchen-title">From the kitchen<br />to your table.</h2>
          <a href="#discover" className="fr-bag">Find a kitchen <ArrowUpRight size={17} /></a>
        </div>
      </section>
      <section id="offers" className="fr-container fr-offer-carousel" aria-label="Offers and ways to save">
        <div className="fr-offer-slide" key={index}>
          <span className="fr-kicker"><Ticket size={18} /> Offers &amp; savings</span>
          <h2>{offer.title}</h2>
          <p>{offer.body}</p>
          <Link className="fr-bag" to={offer.to}>{offer.label} <ArrowUpRight size={17} /></Link>
        </div>
        <div className="fr-slider-controls fr-offer-controls">
          <button type="button" aria-label="Previous offer" onClick={() => setIndex(value => (value - 1 + offers.length) % offers.length)}><ArrowLeft size={20} /></button>
          <div className="fr-offer-dots" aria-label="Choose an offer">
            {offers.map((entry, position) => <button key={entry.title} type="button" aria-label={entry.title} aria-pressed={index === position} onClick={() => setIndex(position)} />)}
          </div>
          <span className="fr-visually-hidden" aria-live="polite">{offer.title}</span>
          <button type="button" aria-label="Next offer" onClick={() => setIndex(value => (value + 1) % offers.length)}><ArrowRight size={20} /></button>
        </div>
      </section>
    </>
  )
}

export default function DiningExperience({ restaurants, catalogLoading, children, results }: {
  restaurants: Restaurant[]
  catalogLoading: boolean
  children: ReactNode
  results?: ReactNode
}) {
  const { user } = useAuth()
  const [selection, setSelection] = useState('')
  const [menu, setMenu] = useState<LiveMenu | null>(null)
  const [menuError, setMenuError] = useState('')
  const [retry, setRetry] = useState(0)
  const [cart, setCart] = useState<CartData | null>(null)
  const [cartError, setCartError] = useState(false)
  const [cartUpdated, setCartUpdated] = useState('')
  const [cartPending, setCartPending] = useState(false)
  const [angle, setAngle] = useState(0)
  const [chapter, setChapter] = useState('')
  const cartVersion = useRef(0)
  const openRestaurants = restaurants.filter(restaurant => restaurant.is_open !== false)
  const slug = selection || openRestaurants[0]?.slug || ''
  const liveMenu = menu?.slug === slug ? menu : null
  const dishes = liveMenu?.menu ?? []
  // The demo API has generic course SVGs for most dishes. Keep the explicitly
  // labeled photo preview until a kitchen has eight dish-specific images.
  const photographed = dishes.filter(dish => {
    const photo = editorialDishImage(dish.image_url, dish.name)
    return photo && !photo.startsWith('/images/demo/')
  })
  const signatures = photographed.length >= 8 ? photographed.slice(0, 8) : []
  const slideCount = signatures.length || editorialPlates.length
  const current = ((angle % slideCount) + slideCount) % slideCount
  const plates = signatures.length
    ? signatures.map(dish => ({ id: dish.id, name: dish.name, photo: dish.image_url }))
    : editorialPlates.map(plate => ({ id: plate.name, name: plate.name, photo: plate.photo }))
  const active = signatures[current]
  const editorial = editorialPlates[current % editorialPlates.length]
  const chapters = [...new Set(dishes.map(dish => dish.category))]
  const visibleDishes = chapter ? dishes.filter(dish => dish.category === chapter) : dishes

  useEffect(() => {
    if (!slug) return
    const controller = new AbortController()
    setMenuError('')
    apiRequest<LiveMenu>(`/restaurants/${encodeURIComponent(slug)}/`, { signal: controller.signal }, false)
      .then(data => { if (!controller.signal.aborted) setMenu(data) })
      .catch(error => { if (!controller.signal.aborted) setMenuError(error instanceof Error ? error.message : 'Menu unavailable.') })
    return () => controller.abort()
  }, [slug, retry])

  useEffect(() => {
    setCart(null)
    setCartError(false)
    setCartUpdated('')
    if (user?.role !== 'customer') return
    const version = cartVersion.current
    const controller = new AbortController()
    apiRequest<CartData>('/cart/', { signal: controller.signal })
      .then(data => { if (!controller.signal.aborted && version === cartVersion.current) setCart(data) })
      .catch(() => { if (!controller.signal.aborted && version === cartVersion.current) setCartError(true) })
    return () => controller.abort()
  }, [user])

  const count = cart?.lines.reduce((total, line) => total + line.quantity, 0) ?? 0
  return (
    <>
      <section className="fr-table-hero" aria-labelledby="fr-hero-title">
        <div className="fr-container fr-table-layout">
          <div className="fr-table-intro">
            <span className="fr-kicker">Local kitchens. Delivered.</span>
            <h1 id="fr-hero-title">Dinner<br /> is <em>served.</em></h1>
            <p>Choose a kitchen, spin through its dishes, and make the table yours.</p>
            {children}
          </div>
          <DinnerTable plates={plates} turn={angle} setTurn={setAngle} />
          <div className="fr-table-caption">
            <div key={active?.id ?? editorial.name} className="fr-orbit-details">
              <div className="fr-orbit-detail-photo">
                <FoodImage src={active ? active.image_url : editorial.photo} dishName={active?.name} widthHint={720} previewWidth={240} width="520" height="350" fetchPriority="high" alt="" />
                <span className="fr-ingredient-flecks" aria-hidden="true"><i/><i/><i/><i/></span>
              </div>
              <span className="fr-kicker">{active ? liveMenu?.name : 'Visual preview'}</span>
              <h2>{active?.name ?? editorial.name}</h2>
              {active ? <p>{rupees.format(Number(active.effective_price))}</p> : <small>Illustrative dishes</small>}
              {active?.description && <p className="fr-orbit-description">{active.description}</p>}
            </div>
            <span className="fr-visually-hidden" role="status">
              {active ? `${active.name}, ${rupees.format(Number(active.effective_price))}` : `Visual preview: ${editorial.name}`}
            </span>
            <div className="fr-slider-controls">
              {slideCount > 1 && <>
                <button type="button" aria-label="Previous dish" onClick={() => setAngle(value => value - 1)}><ArrowLeft size={20} /></button>
                <span>{current + 1} / {slideCount}</span>
                <button type="button" aria-label="Next dish" onClick={() => setAngle(value => value + 1)}><ArrowRight size={20} /></button>
              </>}
            </div>
            {active && liveMenu ? <Link to={`/restaurants/${liveMenu.slug}#dish-${active.id}`} className="fr-bag">Order this dish <ArrowUpRight size={17} /></Link> : <Link to={editorial.to} className="fr-bag">Find food <ArrowDown size={17} /></Link>}
          </div>
        </div>
      </section>
      {results}
      <section id="build-a-meal" className="fr-container fr-section fr-meal" aria-labelledby="fr-meal-title">
        <div className="fr-section-heading">
          <div><span className="fr-kicker">Build your meal</span><h2 id="fr-meal-title">Set the table.</h2></div>
          {Boolean(openRestaurants.length) && <label className="fr-kitchen-select">Choose a kitchen
            <select value={slug} disabled={cartPending} onChange={event => {
              setSelection(event.target.value)
              setMenuError('')
              setChapter('')
              setAngle(0)
            }}>
              {openRestaurants.map(restaurant => <option value={restaurant.slug} key={restaurant.id}>{restaurant.name}</option>)}
            </select>
          </label>}
        </div>
        <div className="fr-meal-layout fr-meal-with-board">
          <div className="fr-meal-board" aria-label="Dishes on your table">
            <div className="fr-meal-board-inner">
              {!cart?.lines.length && <p>Your dishes will appear here.</p>}
              {cart?.lines.slice(0, 8).map((line, index, lines) => {
                const radians = index * 2 * Math.PI / lines.length
                const radius = lines.length === 1 ? 0 : 33
                return <figure className="fr-board-dish" key={line.id} style={{
                  left: `${50 + radius * Math.sin(radians)}%`,
                  top: `${50 - radius * Math.cos(radians)}%`,
                }}>
                  <FoodImage src={line.image_url} dishName={line.name} widthHint={240} width="180" height="180" loading="lazy" alt="" />
                  <figcaption aria-label={`${line.quantity} × ${line.name}`}>{line.quantity}</figcaption>
                </figure>
              })}
            </div>
          </div>
          <div className="fr-meal-selection">
            {chapters.length > 1 && <div className="fr-filters" aria-label="Filter dishes by category">
              <button type="button" aria-pressed={chapter === ''} onClick={() => setChapter('')}>All dishes</button>
              {chapters.map(category => <button key={category} type="button" aria-pressed={chapter === category} onClick={() => setChapter(category)}>{category}</button>)}
            </div>}
            {menuError ? <div className="fr-preview" role="alert">{menuError} <button type="button" onClick={() => setRetry(value => value + 1)}>Retry</button></div>
              : catalogLoading || (slug && !liveMenu) ? <p role="status">Loading the menu…</p>
              : !visibleDishes.length ? <p className="fr-preview">No dishes are available for this table right now.</p>
              : <div className="fr-dish-reel" role="region" aria-label="Dishes to add to your table" tabIndex={0}>
                {visibleDishes.map(dish => <DishCard key={dish.id} dish={dish} disabled={liveMenu?.is_open === false} locked={cartPending} onPendingChange={setCartPending} onAdded={updated => {
                  cartVersion.current += 1
                  setCart(updated)
                  setCartError(false)
                  setCartUpdated(`${dish.name} added.`)
                }} />)}
              </div>}
          </div>
          <aside className="fr-table-ticket" aria-label="Current cart">
            <ShoppingBag size={21} aria-hidden="true" />
            <h3>Your table</h3>
            {user?.role === 'customer' ? <>
              {cartError ? <p>Cart total unavailable. Open your cart to retry.</p> : <>
                <p aria-live="polite">{cart ? `${count} ${count === 1 ? 'item' : 'items'}` : 'Loading your cart…'}</p>
                {cart?.lines.map(line => <div className="fr-ticket-line" key={line.id}><span>{line.quantity} × {line.name}</span><span>{rupees.format(Number(line.unit_price))} each</span></div>)}
                {cart && <div className="fr-ticket-total"><span>Subtotal</span><strong>{rupees.format(Number(cart.subtotal))}</strong></div>}
              </>}
              {cart?.restaurant && liveMenu && cart.restaurant !== liveMenu.id && <p className="fr-ticket-note">Your cart is from another kitchen. You can order from one kitchen at a time.</p>}
              <span className="fr-visually-hidden" role="status">{cartUpdated}</span>
              <Link className="fr-bag" to="/cart">View cart <ArrowUpRight size={16} /></Link>
            </> : user ? <p>Sign in with a customer account to place an order.</p> : <Link className="fr-bag" to="/login" state={{ from: '/#build-a-meal' }}>Sign in to order <ArrowUpRight size={16} /></Link>}
          </aside>
          {cart && count > 0 && <Link className="fr-meal-mobile-ticket" to="/cart">
            <span>{count} {count === 1 ? 'item' : 'items'} · {rupees.format(Number(cart.subtotal))}</span>
            <span>View cart <ArrowUpRight size={16} /></span>
          </Link>}
        </div>
      </section>
    </>
  )
}

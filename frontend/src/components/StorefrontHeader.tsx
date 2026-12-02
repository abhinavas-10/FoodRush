import { ArrowUpRight, Menu, ShoppingBag, Utensils, X } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import NotificationBell from './NotificationBell'

const workspaces: Record<string, string> = {
  owner: '/owner',
  restaurant_owner: '/owner',
  partner: '/partner',
  delivery_partner: '/partner',
  admin: '/admin-dashboard',
}

export default function StorefrontHeader() {
  const { user, signOut } = useAuth()
  const [open, setOpen] = useState(false)
  const workspace = user && workspaces[user.role]

  return (
    <header className="fr-store-header">
      <div className="fr-container fr-store-bar">
        <Link className="fr-wordmark" to="/" aria-label="FoodRush home">
          <span><Utensils size={19} aria-hidden="true" /></span>FoodRush<i>.</i>
        </Link>
        <nav id="fr-store-nav" aria-label="Main navigation" className={open ? 'fr-store-nav is-open' : 'fr-store-nav'}>
          <Link to="/#build-a-meal" onClick={() => setOpen(false)}>Set the table</Link>
          <Link to="/#discover" onClick={() => setOpen(false)}>Restaurants</Link>
          <Link to="/#offers" onClick={() => setOpen(false)}>Offers</Link>
          {workspace ? <Link to={workspace}>Dashboard <ArrowUpRight size={14} /></Link> : user && <Link to="/orders">Orders</Link>}
          {user?.role === 'customer' && <><Link to="/favorites">Saved</Link><Link to="/account">Account</Link></>}
          {user && <button type="button" onClick={() => { setOpen(false); void signOut() }}>Sign out</button>}
        </nav>
        <div className="fr-store-actions">
          {user ? <NotificationBell /> : <Link className="fr-signin" to="/login">Sign in</Link>}
          <Link className="fr-cart-shortcut" to="/cart" aria-label="Cart"><ShoppingBag size={19} aria-hidden="true" /></Link>
          <Link className="fr-bag fr-order-now" to="/#build-a-meal"><span>Order now</span><ArrowUpRight size={16} aria-hidden="true" /></Link>
          <button className="fr-toggle" type="button" aria-label={open ? 'Close menu' : 'Open menu'} aria-expanded={open} aria-controls="fr-store-nav" onClick={() => setOpen(value => !value)}>
            {open ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
      </div>
    </header>
  )
}

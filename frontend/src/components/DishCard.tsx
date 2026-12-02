import { useRef, useState, type FormEvent } from 'react'
import { LoaderCircle, Plus } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { apiRequest, type CartData, type MenuFood } from '../lib/api'
import FoodImage from './FoodImage'

export const rupees = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 })

export default function DishCard({ dish, disabled = false, locked = false, onAdded, onPendingChange }: {
  dish: MenuFood
  disabled?: boolean
  locked?: boolean
  onAdded?: (cart: CartData) => void
  onPendingChange?: (pending: boolean) => void
}) {
  const { user } = useAuth()
  const { pathname, hash } = useLocation()
  const [options, setOptions] = useState<number[]>([])
  const [busy, setBusy] = useState(false)
  const [status, setStatus] = useState<{ message: string; error: boolean } | null>(null)
  const customization = useRef<HTMLDetailsElement>(null)
  const extras = (dish.option_groups ?? []).flatMap(group => group.options)
    .reduce((total, option) => total + (options.includes(option.id) ? Number(option.price_delta) : 0), 0)

  async function add(event: FormEvent) {
    event.preventDefault()
    if (busy || locked || disabled || user?.role !== 'customer') return
    setStatus(null)
    for (const group of dish.option_groups ?? []) {
      const count = group.options.filter(option => options.includes(option.id)).length
      const min = Math.max(group.min_select, group.required ? 1 : 0)
      if (count < min || count > group.max_select) {
        if (customization.current) customization.current.open = true
        setStatus({ message: `Choose ${min === group.max_select ? min : `${min}–${group.max_select}`} from ${group.name}.`, error: true })
        return
      }
    }
    setBusy(true)
    onPendingChange?.(true)
    try {
      const cart = await apiRequest<CartData>('/cart/items/', {
        method: 'POST',
        body: JSON.stringify({ item_id: dish.id, quantity: 1, selected_options: options }),
      })
      onAdded?.(cart)
      setStatus({ message: 'Added to your cart.', error: false })
    } catch (error) {
      setStatus({ message: error instanceof Error ? error.message : 'Could not add this dish.', error: true })
    } finally {
      setBusy(false)
      onPendingChange?.(false)
    }
  }

  return (
    <article className="fr-dish-card" id={`dish-${dish.id}`}>
      <div className="fr-dish-photo">
        <FoodImage src={dish.image_url} dishName={dish.name} widthHint={720} width="480" height="320" loading="lazy" alt={dish.name} />
      </div>
      <form onSubmit={add}>
        <div className="fr-dish-heading">
          <h3>{dish.name}</h3>
          {dish.is_vegetarian && <span className="fr-diet">Vegetarian</span>}
        </div>
        {dish.description && <p>{dish.description}</p>}
        {Boolean(dish.option_groups?.length) && <details ref={customization} className="fr-dish-options">
          <summary>Customize {dish.name}</summary>
          {dish.option_groups.map(group => (
            <fieldset key={group.id} className="choice-group">
              <legend>{group.name} · {group.required || group.min_select > 0 ? 'Required' : 'Optional'} · up to {group.max_select}</legend>
              {group.options.map(option => (
                <label key={option.id}>
                  <input type="checkbox" disabled={busy || locked} checked={options.includes(option.id)} onChange={() => {
                    setStatus(null)
                    setOptions(current => {
                      if (current.includes(option.id)) return current.filter(id => id !== option.id)
                      if (group.max_select === 1) {
                        const groupIds = new Set(group.options.map(choice => choice.id))
                        return [...current.filter(id => !groupIds.has(id)), option.id]
                      }
                      return [...current, option.id]
                    })
                  }} />
                  {option.name}<span>{Number(option.price_delta) ? rupees.format(Number(option.price_delta)) : 'Included'}</span>
                </label>
              ))}
            </fieldset>
          ))}
        </details>}
        {status && <p className={status.error ? 'form-error' : 'form-success'} role={status.error ? 'alert' : 'status'}>{status.message}</p>}
        <div className="fr-dish-actions">
          <strong>{dish.discount_price && <del>{rupees.format(Number(dish.price))}</del>} {rupees.format(Number(dish.effective_price) + extras)} {extras !== 0 && <small>estimate</small>}</strong>
          {disabled ? <span>Ordering is closed</span> : !user ? <Link className="fr-bag" to="/login" state={{ from: pathname + hash }}>Sign in to order</Link> : user.role === 'customer' ? (
            <button className="fr-bag" disabled={busy || locked} aria-label={`Add ${dish.name} to cart`}>
              {busy ? <LoaderCircle size={16} className="spin" /> : <Plus size={16} />} Add
            </button>
          ) : <span>Customer account required</span>}
        </div>
      </form>
    </article>
  )
}

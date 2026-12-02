import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ArrowLeft, ArrowRight, LoaderCircle, MapPin, Minus, Plus, Trash2 } from 'lucide-react'
import { apiRequest, type CartData, type Order } from '../lib/api'

import FoodImage from '../components/FoodImage'
import StorefrontHeader from '../components/StorefrontHeader'

export default function CartPage() {
  const [cart,setCart]=useState<CartData|null>(null),[address,setAddress]=useState(''),[latitude,setLatitude]=useState(''),[longitude,setLongitude]=useState(''),[error,setError]=useState(''),[loading,setLoading]=useState(true),[submitting,setSubmitting]=useState(false),[order,setOrder]=useState<Order|null>(null)
  const [couponCode,setCouponCode]=useState(''),[coupon,setCoupon]=useState<{discount_amount:string;total:string}|null>(null),[addresses,setAddresses]=useState<{id:number;label:string;address:string;latitude:string|null;longitude:string|null;is_default:boolean}[]>([]),[couponMessage,setCouponMessage]=useState(''),[addressLabel,setAddressLabel]=useState('Home')
  const [updating, setUpdating] = useState(false)
  const [applyingCoupon, setApplyingCoupon] = useState(false)
  const navigate=useNavigate()
  const checkoutLock = useRef(false)
  async function load() {
    setLoading(true)
    setError('')
    try {
      const [data, saved] = await Promise.all([
        apiRequest<CartData>('/cart/'),
        apiRequest<typeof addresses>('/customer/addresses/').catch(() => []),
      ])
      setCart(data)
      setAddresses(saved)
      const preferred = saved.find(entry => entry.is_default)
      if (preferred) {
        setAddress(preferred.address)
        setLatitude(preferred.latitude || '')
        setLongitude(preferred.longitude || '')
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not load your cart.')
    } finally {
      setLoading(false)
    }
  }
  useEffect(()=>{void load()},[])
  async function updateCart(path: string, request: RequestInit) {
    if (updating || submitting || applyingCoupon) return
    setUpdating(true)
    setError('')
    setCoupon(null)
    setCouponMessage('')
    try {
      const result = await apiRequest<CartData | undefined>(path, request)
      setCart(result ?? { restaurant: null, lines: [], subtotal: '0.00', delivery_fee: '0.00' })
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not update your cart.')
    } finally {
      setUpdating(false)
    }
  }
  const quantity = (id: number, value: number) => updateCart(`/cart/items/${id}/`, { method: 'PATCH', body: JSON.stringify({ quantity: value }) })
  const remove = (id: number) => updateCart(`/cart/items/${id}/`, { method: 'DELETE' })
  function useDeviceLocation(){setError('');if(!navigator.geolocation){setError('This browser does not support location access. Enter the map pin manually.');return}navigator.geolocation.getCurrentPosition(position=>{setLatitude(position.coords.latitude.toFixed(6));setLongitude(position.coords.longitude.toFixed(6))},()=>setError('Location was not shared. You can enter coordinates yourself or continue without a map pin.'),{enableHighAccuracy:true,timeout:10000})}
  async function applyCoupon() {
    if (updating || submitting || applyingCoupon || !couponCode.trim()) return
    setApplyingCoupon(true)
    setCouponMessage('')
    try {
      const result = await apiRequest<{ discount_amount: string; total: string }>('/coupons/preview/', {
        method: 'POST',
        body: JSON.stringify({ code: couponCode.trim() }),
      })
      setCoupon(result)
      setCouponMessage(`Coupon applied · save ₹${Number(result.discount_amount).toFixed(2)}`)
    } catch (reason) {
      setCoupon(null)
      setCouponMessage(reason instanceof Error ? reason.message : 'Coupon could not be applied.')
    } finally {
      setApplyingCoupon(false)
    }
  }
  async function saveAddress(){try{const created=await apiRequest<{id:number;label:string;address:string;latitude:string|null;longitude:string|null;is_default:boolean}>('/customer/addresses/',{method:'POST',body:JSON.stringify({label:addressLabel,address,latitude:latitude||null,longitude:longitude||null})});setAddresses(current=>[created,...current.filter(item=>item.id!==created.id)]);setCouponMessage('Delivery address saved to your account.')}catch(e){setError(e instanceof Error?e.message:'Address could not be saved')}}
  async function checkout(event:FormEvent){event.preventDefault();if(checkoutLock.current||updating||submitting||applyingCoupon)return;checkoutLock.current=true;setSubmitting(true);setError('');try{const created=await apiRequest<Order>('/orders/',{method:'POST',body:JSON.stringify({delivery_address:address,payment_method:'cash_on_delivery',delivery_latitude:latitude||null,delivery_longitude:longitude||null,coupon_code:coupon?couponCode:undefined})});setOrder(created);navigate(`/orders/${created.id}`,{state:{placed:true}})}catch(e){setError(e instanceof Error?e.message:'Could not place order')}finally{checkoutLock.current=false;setSubmitting(false)}}
  if(loading)return <main className="page-state"><div className="page-spinner"/><p>Gathering your cart…</p></main>
  if(order)return <><StorefrontHeader /><main className="cart-page fr-shop-page fr-container"><div className="order-success">✳ &nbsp; Order #{order.id} is placed. Demo mode: No real payment will be collected.</div><Link className="back-link" to={`/orders/${order.id}`}>View order details <ArrowRight size={15}/></Link></main></>
  if (!cart && error) return <><StorefrontHeader /><main className="cart-page fr-shop-page fr-container"><div className="empty cart-empty"><h1>Could not load your cart.</h1><p className="form-error" role="alert">{error}</p><button type="button" onClick={() => void load()}>Retry</button></div></main></>
  if(!cart?.lines.length)return <><StorefrontHeader /><main className="cart-page fr-shop-page fr-container"><Link className="back-link" to="/"><ArrowLeft size={15}/> Keep browsing</Link><div className="empty cart-empty"><span>✳</span><h1>Your cart’s taking a little breather.</h1><p>Find something delicious around the corner.</p><Link className="primary-link" to="/">Explore restaurants <ArrowRight size={16}/></Link></div>{error&&<p className="form-error" role="alert">{error}</p>}</main></>
  const delivery=Number(cart.delivery_fee||0)
  return <><StorefrontHeader /><main className="cart-page fr-shop-page fr-container"><Link className="back-link" to="/"><ArrowLeft size={15}/> Keep browsing</Link><div className="page-title"><div><span className="fr-kicker">FoodRush checkout</span><h1>Make it dinner.</h1><p>{cart.lines.length} tasty {cart.lines.length===1?'choice':'choices'} from one local kitchen.</p></div></div><div className="checkout-steps"><span className="complete">1 · Your food</span><i/><span className="current" aria-current="step">2 · Delivery & payment</span><i/><span>3 · Confirmation</span></div><div className="cart-layout"><section className="cart-lines" aria-labelledby="fr-bag-title"><h2 id="fr-bag-title" className="fr-checkout-title">Your bag</h2>{cart.lines.map(line=><article className="cart-line" key={line.id}><FoodImage className="fr-cart-photo" src={line.image_url} widthHint={320} width="320" height="280" loading="lazy" alt=""/><div className="cart-line-details"><h2>{line.name}</h2><p>{line.selected_options.map(o=>o.name).join(', ')||'The original, just right.'}</p><strong>₹{line.unit_price}</strong></div><div className="quantity"><button disabled={updating||submitting||applyingCoupon} aria-label={`Remove one ${line.name}`} onClick={()=>line.quantity===1?void remove(line.id):void quantity(line.id,line.quantity-1)}><Minus size={14}/></button><span>{line.quantity}</span><button disabled={updating||submitting||applyingCoupon||line.quantity>=99} aria-label={`Add one ${line.name}`} onClick={()=>void quantity(line.id,line.quantity+1)}><Plus size={14}/></button></div><button className="remove-line" disabled={updating||submitting||applyingCoupon} aria-label={`Remove ${line.name}`} onClick={()=>void remove(line.id)}><Trash2 size={16}/></button></article>)}<button className="clear-cart" disabled={updating||submitting||applyingCoupon} onClick={()=>void updateCart('/cart/',{method:'DELETE'})}>Clear cart</button></section><aside className="checkout-box"><h2 className="fr-checkout-title">Delivery &amp; payment</h2><form onSubmit={checkout}>{addresses.length>0&&<label>Saved address<select aria-label="Choose a saved address" defaultValue="" onChange={e=>{const saved=addresses.find(x=>x.id===Number(e.target.value));if(saved){setAddress(saved.address);setLatitude(saved.latitude||'');setLongitude(saved.longitude||'')}}}><option value="">Enter a new address</option>{addresses.map(saved=><option key={saved.id} value={saved.id}>{saved.label} · {saved.address}</option>)}</select></label>}<Link to="/account">Edit or delete saved addresses</Link><label>Delivery address<textarea required minLength={8} maxLength={500} value={address} onChange={e=>setAddress(e.target.value)} placeholder="Flat, street, neighbourhood, city"/></label><div className="save-address-row"><label>Save this address as<input value={addressLabel} onChange={e=>setAddressLabel(e.target.value)} maxLength={40}/></label><button type="button" onClick={()=>void saveAddress()} disabled={address.trim().length<8}>Save address</button></div><button type="button" className="location-consent-button" onClick={useDeviceLocation}><MapPin size={15}/> Use my location for the delivery pin</button><div className="coordinate-inputs"><label>Latitude<input type="number" min="-90" max="90" step="any" value={latitude} onChange={e=>setLatitude(e.target.value)} placeholder="Optional"/></label><label>Longitude<input type="number" min="-180" max="180" step="any" value={longitude} onChange={e=>setLongitude(e.target.value)} placeholder="Optional"/></label></div><fieldset className="payment-methods"><legend>Demo ordering</legend><p>Demo mode: No real payment will be collected.</p><label><input type="radio" name="payment" checked readOnly/> Demo order — no payment</label><label><input type="radio" name="payment" disabled/> Online Payment — Coming Soon</label></fieldset><div className="coupon-entry"><label>Coupon code<input value={couponCode} disabled={applyingCoupon||submitting} onChange={e=>{setCouponCode(e.target.value.toUpperCase());setCoupon(null);setCouponMessage('')}} placeholder="Enter a code"/></label><button type="button" disabled={applyingCoupon||updating||submitting||!couponCode.trim()} onClick={()=>void applyCoupon()}>{applyingCoupon?'Checking…':'Apply'}</button>{couponMessage&&<small role="status">{couponMessage}</small>}</div><div className="bill"><span>Item total</span><strong>₹{Number(cart.subtotal).toFixed(2)}</strong><span>Delivery fee</span><strong>₹{delivery.toFixed(2)}</strong><span className="bill-total">Demo order total</span><strong className="bill-total">₹{Number(coupon?.total??(Number(cart.subtotal)+delivery)).toFixed(2)}</strong></div><div className="cod-note">Demo only <span>No cash, card, UPI or banking details are required.</span></div>{error&&<div className="form-error" role="alert">{error}</div>}<button className="checkout-button" disabled={submitting||updating||applyingCoupon}>{submitting?<><LoaderCircle size={16} className="spin"/> Placing order</>:<>Place Demo Order <ArrowRight size={16}/></>}</button></form></aside></div></main></>
}

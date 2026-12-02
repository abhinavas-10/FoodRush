import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { ArrowLeft, Check, LoaderCircle, Trash2 } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { apiRequest } from '../lib/api'

type Preferences = { favorite_cuisines: string[]; vegetarian: boolean; preferred_min_price: string | null; preferred_max_price: string | null }
type Address = { id: number; label: string; address: string; latitude: string | null; longitude: string | null; is_default: boolean }

export default function CustomerAccountPage() {
  const { user } = useAuth()
  const [preferences, setPreferences] = useState<Preferences | null>(null)
  const [cuisines, setCuisines] = useState('')
  const [minimum, setMinimum] = useState('')
  const [maximum, setMaximum] = useState('')
  const [vegetarian, setVegetarian] = useState(false)
  const [addresses, setAddresses] = useState<Address[]>([])
  const [label, setLabel] = useState('Home')
  const [address, setAddress] = useState('')
  const [makeDefault, setMakeDefault] = useState(false)
  const [editingAddress, setEditingAddress] = useState<Address | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [toast, setToast] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [savedPreferences, savedAddresses] = await Promise.all([
        apiRequest<Preferences>('/customer/preferences/'),
        apiRequest<Address[]>('/customer/addresses/'),
      ])
      setPreferences(savedPreferences)
      setCuisines(savedPreferences.favorite_cuisines.join(', '))
      setMinimum(savedPreferences.preferred_min_price || '')
      setMaximum(savedPreferences.preferred_max_price || '')
      setVegetarian(savedPreferences.vegetarian)
      setAddresses(savedAddresses)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Your account settings could not load.')
    } finally { setLoading(false) }
  }, [])

  useEffect(() => { void load() }, [load])

  async function savePreferences(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      const next = await apiRequest<Preferences>('/customer/preferences/', {
        method: 'PATCH',
        body: JSON.stringify({
          favorite_cuisines: cuisines.split(',').map(value => value.trim()).filter(Boolean),
          vegetarian,
          preferred_min_price: minimum || null,
          preferred_max_price: maximum || null,
        }),
      })
      setPreferences(next)
      setToast('Your food preferences are saved.')
    } catch (cause) { setError(cause instanceof Error ? cause.message : 'Preferences could not be saved.') }
    finally { setSaving(false) }
  }

  async function saveAddress(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      const created = await apiRequest<Address>('/customer/addresses/', {
        method: 'POST',
        body: JSON.stringify({ label, address, is_default: makeDefault, latitude: editingAddress?.latitude ?? null, longitude: editingAddress?.longitude ?? null }),
      })
      setAddresses(current => [created, ...current.filter(item => item.id !== created.id).map(item => makeDefault ? { ...item, is_default: false } : item)])
      setAddress(''); setEditingAddress(null)
      setToast('Delivery address saved.')
    } catch (cause) { setError(cause instanceof Error ? cause.message : 'Address could not be saved.') }
    finally { setSaving(false) }
  }

  async function removeAddress(id: number) {
    setError('')
    try {
      await apiRequest(`/customer/addresses/?id=${id}`, { method: 'DELETE' })
      setAddresses(current => current.filter(item => item.id !== id))
    } catch (cause) { setError(cause instanceof Error ? cause.message : 'Address could not be removed.') }
  }

  return <main className="account-page wrap">
    <Link className="back-link" to="/"><ArrowLeft size={15} /> Discover</Link>
    <div className="page-title"><div><small className="eyebrow">YOUR FOODRUSH</small><h1>Account & preferences.</h1><p>Signed in as {user?.username} · {user?.email}</p></div></div>
    {error && <div className="form-error" role="alert">{error}<button className="text-button" onClick={() => void load()}>Retry</button></div>}
    {toast && <p className="account-toast" role="status"><Check size={15} /> {toast}</p>}
    {loading ? <div className="account-loading" aria-label="Loading account"><div /><div /></div> : preferences && <div className="account-grid">
      <section className="account-panel"><div><small className="eyebrow">PERSONALIZED DISCOVERY</small><h2>Your food preferences</h2><p>These settings help shape recommendations. Change them any time.</p></div>
        <form className="account-form" onSubmit={savePreferences}>
          <label>Favorite cuisines <span>Separate with commas</span><input value={cuisines} onChange={event => setCuisines(event.target.value)} maxLength={1000} placeholder="Indian, Italian, Japanese" /></label>
          <label className="account-check"><input type="checkbox" checked={vegetarian} onChange={event => setVegetarian(event.target.checked)} /> Prefer vegetarian dishes</label>
          <div className="account-price-range"><label>Minimum dish price<input type="number" min="0" step="0.01" value={minimum} onChange={event => setMinimum(event.target.value)} placeholder="No minimum" /></label><label>Maximum dish price<input type="number" min="0" step="0.01" value={maximum} onChange={event => setMaximum(event.target.value)} placeholder="No maximum" /></label></div>
          <button className="account-primary" disabled={saving}>{saving ? <LoaderCircle size={15} className="spin" /> : <Check size={15} />} Save preferences</button>
        </form>
      </section>
      <section className="account-panel"><div><small className="eyebrow">READY WHEN YOU ARE</small><h2>Saved delivery addresses</h2><p>Choose a default address or keep a few places on hand.</p></div>
        <div className="saved-address-list">{addresses.map(item => <article className="saved-address" key={item.id}><span><strong>{item.label}{item.is_default && <em>Default</em>}</strong><small>{item.address}</small></span><button type="button" disabled={saving} onClick={()=>{setEditingAddress(item);setLabel(item.label);setAddress(item.address);setMakeDefault(item.is_default);document.getElementById('saved-address-text')?.focus()}}>Edit {item.label}</button><button aria-label={`Remove ${item.label} address`} onClick={() => void removeAddress(item.id)}><Trash2 size={15} /></button></article>)}{!addresses.length && <p className="account-empty">No saved addresses yet.</p>}</div>
        <form className="account-form address-form" onSubmit={saveAddress}><label>Label<input readOnly={Boolean(editingAddress)} required maxLength={40} value={label} onChange={event => setLabel(event.target.value)} placeholder="Home, work, ..." /></label><label>Delivery address<textarea id="saved-address-text" required minLength={8} maxLength={500} value={address} onChange={event => setAddress(event.target.value)} placeholder="Flat, street, neighbourhood, city" /></label><label className="account-check"><input type="checkbox" checked={makeDefault} onChange={event => setMakeDefault(event.target.checked)} /> Make this my default address</label><button className="account-primary" disabled={saving}>{saving ? <LoaderCircle size={15} className="spin" /> : <Check size={15} />} {editingAddress?'Update address':'Save address'}</button>{editingAddress&&<button type="button" onClick={()=>{setEditingAddress(null);setAddress('');setLabel('Home');setMakeDefault(false)}}>Cancel editing</button>}</form>
      </section>
    </div>}
  </main>
}

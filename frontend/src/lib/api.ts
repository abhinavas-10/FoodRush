import type { Page, Restaurant } from '../types'
export type { Page } from '../types'
export const API = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
const ACCESS = 'foodrush.access'
const REFRESH = 'foodrush.refresh'
export type ApiUser = { id: number; username: string; email: string; role: string }
export type MenuChoice = { id: number; name: string; price_delta: string }
export type MenuGroup = { id: number; name: string; required: boolean; min_select: number; max_select: number; options: MenuChoice[] }
export type MenuFood = { id: number; name: string; description: string; price: string; discount_price: string|null; effective_price: string; image_url: string; is_vegetarian: boolean; is_available?:boolean; dietary_tags?:string[]; stock_quantity?:number|null; available_from?:string|null; available_until?:string|null; category: string; option_groups: MenuGroup[] }
export type CartLine = { id: number; item_id: number; name: string; image_url: string; quantity: number; selected_options: MenuChoice[]; unit_price: string }
export type CartData = { restaurant: number | null; delivery_fee: string; lines: CartLine[]; subtotal: string }
export type Order = { id: number; restaurant: number; restaurant_name: string; status: string; delivery_address: string; delivery_latitude:string|null;delivery_longitude:string|null;restaurant_location:{latitude:string;longitude:string}|null;delivery_location:{latitude:string;longitude:string;simulated:boolean}|null;delivery_partner:number|null;delivery_partner_info:{name:string;phone:string}|null;estimated_delivery_at:string|null;subtotal: string; delivery_fee: string; discount_amount: string; total: string; payment_method: string; payment_status: string; estimated_prep_minutes:number; created_at: string; lines: {id:number;item_name:string;quantity:number;unit_price:string;options_snapshot:MenuChoice[]}[];status_history:{status:string;note:string;created_at:string}[] }
export function responsiveFoodImage(url:string,width:number){
  if(!url||!url.includes('res.cloudinary.com/'))return url
  return url.replace('/upload/','/upload/f_auto,q_auto,w_'+Math.max(320,Math.min(1600,width))+'/')
}

export function getStoredUser(): ApiUser | null {
  try { const raw = sessionStorage.getItem('foodrush.user'); return raw ? JSON.parse(raw) as ApiUser : null } catch { return null }
}
export function storeSession(data: { access: string; refresh: string; user: ApiUser }) {
  sessionStorage.setItem(ACCESS, data.access); sessionStorage.setItem(REFRESH, data.refresh); sessionStorage.setItem('foodrush.user', JSON.stringify(data.user))
  window.dispatchEvent(new Event('foodrush-auth'))
}
export function clearSession() {
  sessionStorage.removeItem(ACCESS); sessionStorage.removeItem(REFRESH); sessionStorage.removeItem('foodrush.user')
  window.dispatchEvent(new Event('foodrush-auth'))
}
let refreshInFlight: Promise<string | null> | null = null
async function refreshAccess(): Promise<string | null> {
  if (refreshInFlight) return refreshInFlight
  const refresh = sessionStorage.getItem(REFRESH)
  if (!refresh) return null
  refreshInFlight = (async () => {
    try {
      const response = await fetch(`${API}/auth/token/refresh/`, { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({refresh}) })
      if (!response.ok) {
        // A temporary outage is not an invalid session. Do not sign the user
        // out on 429/5xx, or clear a newer login after this request started.
        if ([400,401].includes(response.status) && sessionStorage.getItem(REFRESH) === refresh) clearSession()
        return null
      }
      const tokens = await response.json() as {access:string;refresh?:string}
      if (sessionStorage.getItem(REFRESH) !== refresh) return null
      sessionStorage.setItem(ACCESS, tokens.access)
      if (tokens.refresh) sessionStorage.setItem(REFRESH, tokens.refresh)
      return tokens.access
    } catch { return null }
  })()
  try { return await refreshInFlight }
  finally { refreshInFlight = null }
}
export async function refreshAccessToken(){return refreshAccess()}
export async function apiRequest<T>(path: string, init: RequestInit = {}, authenticated = true): Promise<T> {
  const headers = new Headers(init.headers)
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type','application/json')
  let token = authenticated ? sessionStorage.getItem(ACCESS) : null
  if (token) headers.set('Authorization', `Bearer ${token}`)
  let response = await fetch(`${API}${path}`, {...init, headers})
  if (response.status === 401 && authenticated && !path.includes('/auth/')) {
    token = await refreshAccess()
    if (token) { headers.set('Authorization',`Bearer ${token}`); response = await fetch(`${API}${path}`,{...init,headers}) }
  }
  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try { const body = await response.json() as Record<string, unknown>; message = typeof body.detail === 'string' ? body.detail : Object.values(body).flat().join(' ') || message } catch { /* response had no JSON body */ }
    throw new Error(message)
  }
  if (response.status === 204 || response.status === 205) return undefined as T
  return response.json() as Promise<T>
}
export async function getRestaurants(search: string, cuisine: string): Promise<Restaurant[]> {
  const params = new URLSearchParams()
  if (search.trim()) params.set('search', search.trim())
  if (cuisine !== 'All') params.set('cuisine', cuisine)
  const data = await apiRequest<Page<Restaurant> | Restaurant[]>(`/restaurants/?${params}`, {}, false)
  return Array.isArray(data) ? data : data.results
}

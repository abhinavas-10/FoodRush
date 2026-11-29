import type { Page, Restaurant } from '../types'
const API = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
export async function getRestaurants(search: string, cuisine: string): Promise<Restaurant[]> {
  const params = new URLSearchParams()
  if (search.trim()) params.set('search', search.trim())
  if (cuisine !== 'All') params.set('cuisine', cuisine)
  const response = await fetch(`${API}/restaurants/?${params}`)
  if (!response.ok) throw new Error('Could not load restaurants')
  const data = await response.json() as Page<Restaurant> | Restaurant[]
  return Array.isArray(data) ? data : data.results
}

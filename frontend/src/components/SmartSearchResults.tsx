import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { apiRequest } from '../lib/api'
import FoodImage from './FoodImage'

type FoodResult={id:number;name:string;description:string;effective_price:string;image_url:string;restaurant:string;restaurant_slug:string;is_vegetarian:boolean;cuisine:string}
type Results={items:FoodResult[];restaurants:{id:number;name:string;slug:string;cuisine:string;rating:string;image_url:string}[]}
export default function SmartSearchResults({query}:{query:string}) {
  const [results,setResults]=useState<Results>({items:[],restaurants:[]}),[loading,setLoading]=useState(false),[error,setError]=useState('')
  useEffect(()=>{if(query.trim().length<2){setResults({items:[],restaurants:[]});return}const controller=new AbortController();const timer=window.setTimeout(()=>{setLoading(true);setError('');apiRequest<Results>(`/search/?q=${encodeURIComponent(query)}`,{signal:controller.signal}).then(data=>setResults(data)).catch(e=>{if(!controller.signal.aborted)setError(e instanceof Error?e.message:'Search could not load')}).finally(()=>{if(!controller.signal.aborted)setLoading(false)})},320);return()=>{controller.abort();clearTimeout(timer)}},[query])
  if(query.trim().length<2)return null
  return <section className="smart-search wrap" aria-live="polite"><div className="section-head"><div><small className="eyebrow">SMART SEARCH</small><h2>Matches for <em>{query}</em></h2></div></div>{loading&&<p role="status">Searching menus and restaurants…</p>}{error&&<p role="alert">{error}</p>}{!loading&&!error&&!results.items.length&&!results.restaurants.length&&<p>No matches yet. Try a dish, cuisine, dietary term, or price such as “biryani under 200”.</p>}<div className="smart-search-grid">{results.items.slice(0,8).map((food,i)=><article key={`i${food.id}`}><Link to={`/restaurants/${food.restaurant_slug}`}><FoodImage src={food.image_url} widthHint={360} width="360" height="240" loading={i>2?'lazy':'eager'} alt={food.name}/><b>{food.name}</b></Link><small>{food.restaurant} · ₹{Number(food.effective_price).toFixed(0)}{food.is_vegetarian?' · Vegetarian':''}</small></article>)}{results.restaurants.slice(0,4).map(place=><Link className="smart-search-place" key={`r${place.id}`} to={`/restaurants/${place.slug}`}><FoodImage src={place.image_url} widthHint={300} width="300" height="180" loading="lazy" alt={`Food from ${place.name}`}/><span>{place.name}<small>{place.cuisine} · ★ {place.rating}</small></span></Link>)}</div></section>
}

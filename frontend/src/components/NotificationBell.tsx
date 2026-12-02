import { useCallback, useEffect, useRef, useState } from 'react'
import { Bell, CheckCheck, ChevronRight } from 'lucide-react'
import { Link } from 'react-router-dom'
import { apiRequest, type Page } from '../lib/api'
import { useRealtime } from '../lib/realtime'
type Notice={id:number;kind:string;title:string;body:string;link:string;is_read:boolean;created_at:string}
type NoticePage=Page<Notice>&{unread_count:number}
const preferenceTypes:[string,string][]=[['order.placed','Order placed'],['order.accepted','Restaurant updates'],['order.preparing','Food preparation'],['order.ready_for_pickup','Ready for pickup'],['order.picked_up','Order picked up'],['order.out_for_delivery','Out for delivery'],['order.delivered','Order delivered'],['order.cancelled','Order cancelled'],['order.rejected','Order rejected'],['payment.paid','Payment received'],['payment.failed','Payment failed'],['delivery.assigned','Delivery partner assigned'],['delivery.ready','Partner pickup ready'],['owner.order.placed','Incoming restaurant order'],['owner.order.cancelled','Restaurant order cancelled'],['owner.delivery.assigned','Delivery partner assigned']]
export default function NotificationBell(){
  const seen = useRef(new Set<number>())
  const toastTimer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined)
  useEffect(()=>()=>{if(toastTimer.current!==undefined)clearTimeout(toastTimer.current)},[])
  const [data,setData]=useState<NoticePage|null>(null),[open,setOpen]=useState(false),[error,setError]=useState(''),[preferences,setPreferences]=useState<Record<string,boolean>|null>(null),[showPreferences,setShowPreferences]=useState(false),[toast,setToast]=useState('')
  const load=useCallback(async()=>{try{setData(await apiRequest<NoticePage>('/notifications/?page_size=8'));setError('')}catch(e){setError(e instanceof Error?e.message:'Could not load notifications')}},[])
  useEffect(()=>{void load()},[load])
  const realtime=useRealtime(null,true,message=>{
    if(message.type!=='notification.new')return
    const notice=message.notification as {id?:number;title?:string}|undefined
    if(notice?.id!==undefined){
      if(seen.current.has(notice.id))return
      seen.current.add(notice.id)
      if(seen.current.size>100)seen.current.delete(seen.current.values().next().value!)
    }
    void load();setToast(notice?.title||'New FoodRush notification')
    if(toastTimer.current!==undefined)clearTimeout(toastTimer.current)
    toastTimer.current=setTimeout(()=>setToast(''),3500)
  })
  useEffect(()=>{if(realtime)return;const timer=setInterval(()=>void load(),30000);return()=>clearInterval(timer)},[realtime,load])
  async function markRead(item:Notice){if(item.is_read)return;try{await apiRequest(`/notifications/${item.id}/`,{method:'PATCH',body:JSON.stringify({is_read:true})});setData(d=>d?{...d,unread_count:Math.max(0,d.unread_count-1),results:d.results.map(n=>n.id===item.id?{...n,is_read:true}:n)}:d)}catch(e){setError(e instanceof Error?e.message:'Could not update notification')}}
  async function markAll(){try{await apiRequest('/notifications/',{method:'PATCH',body:JSON.stringify({mark_all:true})});setData(d=>d?{...d,unread_count:0,results:d.results.map(n=>({...n,is_read:true}))}:d)}catch(e){setError(e instanceof Error?e.message:'Could not update notifications')}}
  async function showPrefs(){try{const response=await apiRequest<{enabled_types:Record<string,boolean>}>('/notification-preferences/');setPreferences(response.enabled_types);setShowPreferences(v=>!v)}catch(e){setError(e instanceof Error?e.message:'Could not load notification preferences')}}
  async function togglePreference(kind:string,value:boolean){const current=preferences||{};setPreferences({...current,[kind]:value});try{const response=await apiRequest<{enabled_types:Record<string,boolean>}>('/notification-preferences/',{method:'PATCH',body:JSON.stringify({enabled_types:{[kind]:value}})});setPreferences(response.enabled_types)}catch(e){setPreferences(current);setError(e instanceof Error?e.message:'Could not save notification preference')}}
  return <div className="notification-wrap">{toast&&<div className="notification-toast" role="status">{toast}</div>}<button className="notification-trigger" aria-label={`Notifications, ${data?.unread_count||0} unread`} aria-expanded={open} onClick={()=>setOpen(v=>!v)}><Bell size={17}/>{Boolean(data?.unread_count)&&<i>{data?.unread_count}</i>}</button>{open&&<><button className="notification-dismiss" aria-label="Close notifications" onClick={()=>setOpen(false)}/><section className="notification-popover" aria-label="Notifications"><header><div><strong>Notifications</strong><small>{realtime?'Live updates on':'Live updates reconnecting'}</small></div><div className="notification-header-actions"><button onClick={()=>void showPrefs()}>Preferences</button>{Boolean(data?.unread_count)&&<button onClick={()=>void markAll()}><CheckCheck size={14}/> Read all</button>}</div></header>{showPreferences&&<div className="notification-preferences"><strong>In-app alerts</strong>{preferenceTypes.map(([kind,name])=><label key={kind}><span>{name}</span><input type="checkbox" checked={preferences?.[kind]??true} onChange={e=>void togglePreference(kind,e.target.checked)}/></label>)}</div>}{error&&<p className="notification-error" role="alert">{error}</p>}{data?.results.length?data.results.map(item=><Link key={item.id} className={`notification-item ${item.is_read?'read':''}`} to={item.link||'/'} onClick={()=>{void markRead(item);setOpen(false)}}><span><strong>{item.title}</strong><small>{item.body}</small><time>{new Date(item.created_at).toLocaleString()}</time></span><ChevronRight size={15}/></Link>):<p className="notification-empty">You’re all caught up.</p>}</section></>}</div>
}

import { BarChart3, Bike, LayoutDashboard, LogOut, Menu, Settings2, Store, Users, X, ClipboardList } from 'lucide-react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import { useState } from 'react'
import { useAuth } from '../auth/AuthContext'
import NotificationBell from './NotificationBell'

const menus={owner:[['/owner','Overview',LayoutDashboard],['/owner?tab=orders','Orders',ClipboardList],['/owner?tab=menu','Menu & profile',Store]],partner:[['/partner','My deliveries',Bike]],admin:[['/admin-dashboard','Overview',BarChart3],['/admin-dashboard?tab=users','People',Users],['/admin-dashboard?tab=restaurants','Restaurants',Store],['/admin-dashboard?tab=orders','Orders',ClipboardList],['/admin-dashboard?tab=categories','Categories',Settings2]]} as const
export default function DashboardShell({kind}:{kind:'owner'|'partner'|'admin'}){
  const {user,signOut}=useAuth();const [mobileOpen,setMobileOpen]=useState(false)
  const labels={owner:'Restaurant workspace',partner:'Delivery workspace',admin:'Platform administration'}
  const title=labels[kind]
  return <div className={`dashboard-app dashboard-${kind}`}><aside className={`dashboard-sidebar ${mobileOpen?'is-open':''}`}><Link className="dash-brand" to="/"><span>✳</span> foodrush</Link><div className="dash-workspace"><small>WORKSPACE</small><strong>{title}</strong></div><nav>{menus[kind].map(([to,label,Icon])=><NavLink key={label} to={to} end={to==='/owner'||to==='/partner'||to==='/admin-dashboard'} onClick={()=>setMobileOpen(false)}><Icon size={17}/>{label}</NavLink>)}</nav><div className="dash-sidebar-bottom"><span className="dash-avatar">{user?.username.slice(0,1).toUpperCase()}</span><div><strong>{user?.username}</strong><small>{user?.role.replace('_',' ')}</small></div><button aria-label="Sign out" onClick={()=>void signOut()}><LogOut size={16}/></button></div></aside><main className="dashboard-main"><header className="dashboard-topbar"><button className="dash-mobile-menu" aria-label={mobileOpen?'Close menu':'Open menu'} onClick={()=>setMobileOpen(v=>!v)}>{mobileOpen?<X size={19}/>:<Menu size={19}/>}</button><div><small>FOODRUSH · {kind.toUpperCase()}</small><strong>{title}</strong></div><div className="topbar-actions"><NotificationBell/><Link to="/" className="view-store">View FoodRush ↗</Link></div></header><section className="dashboard-content"><Outlet/></section></main>{mobileOpen&&<button className="dash-scrim" aria-label="Close navigation" onClick={()=>setMobileOpen(false)}/>}</div>
}

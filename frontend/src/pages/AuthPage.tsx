import { FormEvent, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { ArrowLeft, ArrowRight, LoaderCircle } from 'lucide-react'
import { apiRequest, type ApiUser } from '../lib/api'
import { getStoredUser } from '../lib/api'
import { saveAuthSession } from '../auth/AuthContext'

type Session = {access:string;refresh:string;user:ApiUser}
export default function AuthPage({mode}:{mode:'login'|'register'}) {
  const register = mode === 'register'
  const [email,setEmail]=useState(''),[username,setUsername]=useState(''),[password,setPassword]=useState(''),[error,setError]=useState(''),[busy,setBusy]=useState(false),[showPassword,setShowPassword]=useState(false)
  const navigate=useNavigate(), location=useLocation()
  async function submit(event:FormEvent) {
    event.preventDefault(); if(busy)return; setError(''); setBusy(true)
    try {
      if (register) {
        const session=await apiRequest<Session>('/auth/register/',{method:'POST',body:JSON.stringify({username,email,password})},false)
        saveAuthSession(session)
      } else {
        const session=await apiRequest<Session>('/auth/login/',{method:'POST',body:JSON.stringify({email,password})},false)
        saveAuthSession(session)
      }
      const from=(location.state as {from?:string}|null)?.from
      const roleHome=getStoredUser()?.role||'customer'
      const fallback=roleHome==='admin'?'/admin-dashboard':(['restaurant_owner','owner'].includes(roleHome)?'/owner':(['delivery_partner','partner'].includes(roleHome)?'/partner':'/'))
      navigate(from || fallback,{replace:true})
    } catch (e) { setError(e instanceof Error?e.message:'Could not authenticate. Try again.') }
    finally {setBusy(false)}
  }
  return <main className="auth-page"><Link className="auth-back" to="/"><ArrowLeft size={16}/> Back to FoodRush</Link><section className="auth-card"><span className="auth-mark">✳</span><small className="eyebrow">{register?'YOUR TABLE IS WAITING':'GOOD TO HAVE YOU BACK'}</small><h1>{register?'Come on in.':'Welcome back.'}</h1><p>{register?'Make room for something delicious.':'Your next good meal is just around the corner.'}</p><form onSubmit={submit}>
    {register&&<label>Choose a username<input autoComplete="username" required minLength={3} value={username} onChange={e=>setUsername(e.target.value)} placeholder="e.g. sam.taylor"/><small className="field-hint">Use letters, numbers, dots, underscores or hyphens.</small></label>}
    <label>Email address<input type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/></label>
    <label>Password<input type={showPassword?'text':'password'} autoComplete={register?'new-password':'current-password'} required minLength={register?8:1} value={password} onChange={e=>setPassword(e.target.value)} placeholder={register?'At least 8 characters':'Your password'}/></label>
    <button type="button" className="text-button" aria-pressed={showPassword} onClick={()=>setShowPassword(value=>!value)}>{showPassword?'Hide password':'Show password'}</button>
    {error&&<div className="form-error" role="alert">{error}</div>}
    <button disabled={busy}>{busy?<><LoaderCircle size={16} className="spin"/> Please wait</>:<>{register?'Create my account':'Sign in'} <ArrowRight size={16}/></>}</button>
  </form><div className="auth-switch">{register?'Already have an account?':'New to FoodRush?'} <Link to={register?'/login':'/register'}>{register?'Sign in':'Create an account'}</Link></div><small className="auth-cod">Demo mode: No real payment will be collected.</small></section></main>
}

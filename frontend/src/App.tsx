import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { lazy, Suspense } from 'react'
import { AuthProvider } from './auth/AuthContext'
import ProtectedRoute from './components/ProtectedRoute'
import BrowsePage from './BrowsePage'
import RoleRoute from './components/RoleRoute'
import DashboardShell from './components/DashboardShell'
const AuthPage=lazy(()=>import('./pages/AuthPage'))
const CartPage=lazy(()=>import('./pages/CartPage'))
const OrdersPage=lazy(()=>import('./pages/OrdersPage'))
const RestaurantPage=lazy(()=>import('./pages/RestaurantPage'))
const OwnerDashboard=lazy(()=>import('./pages/OwnerDashboard'))
const PartnerDashboard=lazy(()=>import('./pages/PartnerDashboard'))
const AdminDashboard=lazy(()=>import('./pages/AdminDashboard'))
const PaymentResultPage=lazy(()=>import('./pages/PaymentResultPage'))
const FavoritesPage=lazy(()=>import('./pages/FavoritesPage'))
const CustomerAccountPage=lazy(()=>import('./pages/CustomerAccountPage'))

export default function App() {
  return <BrowserRouter><AuthProvider><Suspense fallback={<main className="page-state"><div className="page-spinner"/><p>Loading your FoodRush workspace…</p></main>}><Routes>
    <Route path="/" element={<BrowsePage/>}/>
    <Route path="/login" element={<AuthPage mode="login"/>}/>
    <Route path="/register" element={<AuthPage mode="register"/>}/>
    <Route path="/restaurants/:slug" element={<RestaurantPage/>}/>
    <Route element={<ProtectedRoute/>}><Route path="/payments/:id/:outcome" element={<PaymentResultPage/>}/></Route>
    <Route element={<RoleRoute roles={['restaurant_owner','owner']}/> }><Route element={<DashboardShell kind="owner"/>}><Route path="/owner" element={<OwnerDashboard/>}/></Route></Route>
    <Route element={<RoleRoute roles={['delivery_partner','partner']}/> }><Route element={<DashboardShell kind="partner"/>}><Route path="/partner" element={<PartnerDashboard/>}/></Route></Route>
    <Route element={<RoleRoute roles={['admin']}/> }><Route element={<DashboardShell kind="admin"/>}><Route path="/admin-dashboard" element={<AdminDashboard/>}/></Route></Route>
    <Route element={<ProtectedRoute/>}>
      <Route path="/cart" element={<CartPage/>}/>
      <Route path="/favorites" element={<FavoritesPage/>}/>
      <Route path="/account" element={<CustomerAccountPage/>}/>
      <Route path="/orders" element={<OrdersPage/>}/>
      <Route path="/orders/:id" element={<OrdersPage/>}/>
    </Route>
    <Route path="*" element={<Navigate to="/" replace/>}/>
  </Routes></Suspense></AuthProvider></BrowserRouter>
}

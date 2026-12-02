import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { apiRequest } from '../lib/api'

type Payment = { order_id: number; provider: string; status: string; amount_minor: number; currency: string }
export default function PaymentResultPage() {
  const { id } = useParams()
  const [payment, setPayment] = useState<Payment | null>(null)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  useEffect(() => {
    let active = true
    setError('')
    void apiRequest<Payment>(`/payments/${id}/`).then(value => { if (active) setPayment(value) })
      .catch(cause => { if (active) setError(cause instanceof Error ? cause.message : 'Could not read the historical record.') })
    return () => { active = false }
  }, [id, reload])
  return <main className="payment-result-page wrap">
    <h1>Online Payment — Coming Soon</h1>
    <p>Demo mode: No real payment will be collected.</p>
    <p>This page displays historical test records only. It does not initiate or confirm a real payment.</p>
    {error ? <div role="alert">{error}<button onClick={() => setReload(value => value + 1)}>Retry loading record</button></div>
      : payment ? <section className="payment-receipt">
        <div><span>Historical test status</span><strong>{payment.status}</strong></div>
        <div><span>Demo amount</span><strong>{payment.currency} {(payment.amount_minor / 100).toFixed(2)}</strong></div>
        <Link to={`/orders/${payment.order_id}`}>View order</Link>
      </section> : <p role="status">Loading historical record…</p>}
    <Link to="/orders">Order history</Link>
  </main>
}

import { useState, type FormEvent } from 'react'
import { Check, Star } from 'lucide-react'
import { apiRequest } from '../lib/api'

type Review = { id: number; order: number; restaurant: number; rating: number; body: string }

export default function OrderReviewForm({ orderId }: { orderId: number }) {
  const [rating, setRating] = useState(5)
  const [body, setBody] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [submitted, setSubmitted] = useState<Review | null>(null)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      setSubmitted(await apiRequest<Review>('/reviews/', {
        method: 'POST',
        body: JSON.stringify({ order_id: orderId, rating, body: body.trim() }),
      }))
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Your review could not be submitted.')
    } finally {
      setBusy(false)
    }
  }

  return <section className="review-composer" aria-labelledby="review-heading">
    <div><small className="eyebrow">A NOTE FOR THE KITCHEN</small><h2 id="review-heading">How was your order?</h2><p>Reviews are linked to this delivered order.</p></div>
    {submitted ? <p className="review-submitted" role="status"><Check size={17} /> Thanks for sharing your review.</p> : <form onSubmit={submit}>
      <div className="review-rating" role="group" aria-label="Choose a rating">
        {[1, 2, 3, 4, 5].map(value => <button key={value} type="button" aria-label={`${value} star${value === 1 ? '' : 's'}`} aria-pressed={rating === value} onClick={() => setRating(value)}><Star size={22} fill={value <= rating ? 'currentColor' : 'none'} /></button>)}
      </div>
      <label htmlFor={`review-body-${orderId}`}>Your review <span>(optional)</span></label>
      <textarea id={`review-body-${orderId}`} value={body} onChange={event => setBody(event.target.value)} maxLength={1200} placeholder="What did you enjoy?" />
      {error && <p className="form-error" role="alert">{error}</p>}
      <button className="review-submit" type="submit" disabled={busy}>{busy ? 'Sending…' : 'Submit review'}</button>
    </form>}
  </section>
}

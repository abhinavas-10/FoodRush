/** Compatibility notice for historical online orders. Never initiates payment. */
export default function PaymentCheckout(_props: { orderId: number; onFinish: (success: boolean, paymentId?: number) => void }) {
  return <section className="payment-checkout" aria-label="Online payment unavailable">
    <h2>Online Payment — Coming Soon</h2>
    <p>Demo mode: No real payment will be collected.</p>
    <p>Payment integration is postponed. You can place a new demo order without payment.</p>
    <button type="button" disabled>Online Payment — Coming Soon</button>
  </section>
}

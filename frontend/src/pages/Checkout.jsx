import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';

function loadRazorpay() {
  return new Promise(resolve => {
    if (window.Razorpay) return resolve(true);
    const s = document.createElement('script');
    s.src = "https://checkout.razorpay.com/v1/checkout.js";
    s.onload = () => resolve(true);
    s.onerror = () => resolve(false);
    document.body.appendChild(s);
  });
}


export default function Checkout() {
  const { cart, total, clearCart } = useCart();
  const { user } = useAuth();
  const navigate = useNavigate();
  const [address, setAddress] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('cod');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  if (!user || cart.length === 0) {
    navigate('/cart');
    return null;
  }

  const submit = async e => {
    e.preventDefault();
    if (!address.trim()) {
      setError('Please enter a delivery address.');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const { data: order } = await api.post('/orders/', {
        address,
        payment_method: paymentMethod,
        items: cart.map(i => ({ product_id: i.id, quantity: i.qty })),
      });

      // COD: order is placed, nothing more to pay
      if (paymentMethod === 'cod') {
        clearCart();
        navigate('/orders', { state: { success: true } });
        return;
      }

      // Online: load Razorpay checkout widget, create order on server, open popup
      const ok = await loadRazorpay();
      if (!ok) {
        setError('Could not load the payment gateway. Please try again.');
        return;
      }

      const { data: pay } = await api.post(`/orders/${order.id}/create_payment/`);
      const rzp = new window.Razorpay({
        key: pay.key_id,
        amount: pay.amount,
        currency: pay.currency,
        order_id: pay.razorpay_order_id,
        name: 'Multi-Vendor Store',
        description: `Order #MV-${100000 + order.id}`,
        prefill: { name: user.username, email: user.email },
        modal: {
          ondismiss: () => {
            setError('Payment was cancelled. Your order remains pending in Orders.');
          },
        },
        handler: async resp => {
          try {
            await api.post(`/orders/${order.id}/verify_payment/`, {
              razorpay_order_id: resp.razorpay_order_id,
              razorpay_payment_id: resp.razorpay_payment_id,
              razorpay_signature: resp.razorpay_signature,
            });
            clearCart();
            navigate('/orders', { state: { success: true } });
          } catch {
            setError('Payment verification failed. Please contact support.');
          }
        },
      });
      rzp.open();
    } catch (err) {
      setError(err.response?.data?.detail || 'Order placement failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <h1 className="page-title">Checkout</h1>
      <div className="sidebar-layout">
        <form onSubmit={submit} className="card">
          <h3 style={{ marginBottom: 16 }}>Delivery Information</h3>
          {error && <div className="alert alert-error">{error}</div>}
          <div className="form-group">
            <label>Full Name</label>
            <input className="input" value={user.username} readOnly style={{ background: 'var(--bg)' }} />
          </div>
          <div className="form-group">
            <label>Email</label>
            <input className="input" value={user.email} readOnly style={{ background: 'var(--bg)' }} />
          </div>
          <div className="form-group">
            <label>Delivery Address *</label>
            <textarea
              className="input"
              rows={4}
              required
              placeholder="Enter your full delivery address..."
              value={address}
              onChange={e => setAddress(e.target.value)}
            />
          </div>

          <div className="form-group" style={{ paddingTop: 12, borderTop: '1px solid var(--border)' }}>
            <label style={{ marginBottom: 8, display: 'block' }}>Payment Method *</label>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              <label style={{ display: 'flex', alignItems: 'center', gap: 10, cursor: 'pointer' }}>
                <input
                  type="radio"
                  name="payment_method"
                  value="cod"
                  checked={paymentMethod === 'cod'}
                  onChange={() => setPaymentMethod('cod')}
                />
                <span>💵 Cash on Delivery (COD)</span>
              </label>
              <label style={{ display: 'flex', alignItems: 'center', gap: 10, cursor: 'pointer' }}>
                <input
                  type="radio"
                  name="payment_method"
                  value="online"
                  checked={paymentMethod === 'online'}
                  onChange={() => setPaymentMethod('online')}
                />
                <span>💳 Online Payment (Razorpay — Test Mode)</span>
              </label>
            </div>
          </div>

          <button className="btn btn-primary btn-block" disabled={loading} style={{ marginTop: 12 }}>
            {loading ? 'Processing...' : `Place Order — ₹${total.toLocaleString()}`}
          </button>
        </form>

        <div className="card" style={{ alignSelf: 'start' }}>
          <h3 style={{ marginBottom: 12 }}>Order Items</h3>
          {cart.map(item => (
            <div key={item.id} style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 10, fontSize: 14 }}>
              <div>
                <div style={{ fontWeight: 500 }}>{item.name}</div>
                <div style={{ fontSize: 12, color: 'var(--muted)' }}>
                  Qty: {item.qty} × ₹{parseFloat(item.price).toLocaleString()}
                </div>
              </div>
              <div style={{ fontWeight: 600 }}>₹{(parseFloat(item.price) * item.qty).toLocaleString()}</div>
            </div>
          ))}
          <div className="cart-total">
            <span>Total</span>
            <span>₹{total.toLocaleString()}</span>
          </div>
        </div>
      </div>
    </div>
  );
}

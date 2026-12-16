import { useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import api from '../services/api';

const STATUS_CLASS = {
  pending: 'badge-pending',
  shipped: 'badge-shipped',
  delivered: 'badge-delivered',
  cancelled: 'badge-cancelled',
};

export default function OrderDetail() {
  const { id } = useParams();
  const [order, setOrder] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get(`/orders/${id}/`)
      .then(r => setOrder(r.data))
      .catch(() => setError('Order not found or access denied.'))
      .finally(() => setLoading(false));
  }, [id]);

  const downloadInvoice = async () => {
    try {
      const res = await api.get(`/orders/${id}/invoice/`, { responseType: 'text' });
      const win = window.open('', '_blank');
      if (win) {
        win.document.write(res.data);
        win.document.close();
      }
    } catch {
      window.print();
    }
  };

  if (loading) return <div className="loading container">Loading order details...</div>;
  if (error || !order) {
    return (
      <div className="container" style={{ marginTop: 40 }}>
        <div className="alert alert-error">{error || 'Order not found.'}</div>
        <Link to="/orders" className="btn btn-secondary">← Back to Orders</Link>
      </div>
    );
  }

  return (
    <div className="container" style={{ maxWidth: 850 }}>
      <div className="flex-between" style={{ marginBottom: 24 }}>
        <div>
          <Link to="/orders" style={{ fontSize: 13, color: 'var(--primary)' }}>← Back to My Orders</Link>
          <h1 className="page-title" style={{ marginTop: 6, marginBottom: 0 }}>Order #{order.id}</h1>
        </div>
        <button className="btn btn-primary" onClick={downloadInvoice}>
          🖨️ Download / Print Invoice
        </button>
      </div>

      <div className="card" style={{ marginBottom: 24 }}>
        <div className="flex-between">
          <div>
            <p><strong>Customer:</strong> {order.customer_email}</p>
            <p><strong>Order Date:</strong> {new Date(order.created_at).toLocaleString()}</p>
            <p><strong>Delivery Address:</strong> {order.address}</p>
            <p><strong>Payment:</strong> {(order.payment_method || 'cod').toUpperCase()} ({order.payment_status || 'pending'})</p>
          </div>
          <div style={{ textAlign: 'right' }}>
            <span className={`badge ${STATUS_CLASS[order.status]}`}>{order.status}</span>
            <h2 style={{ marginTop: 12 }}>₹{parseFloat(order.total_amount).toLocaleString()}</h2>
          </div>
        </div>
      </div>

      <div className="card" style={{ padding: 0 }}>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Product</th>
                <th>Item Status</th>
                <th>Qty</th>
                <th>Price</th>
                <th>Subtotal</th>
              </tr>
            </thead>
            <tbody>
              {order.items?.map(item => (
                <tr key={item.id}>
                  <td><strong>{item.product_name}</strong></td>
                  <td>
                    <span className={`badge ${STATUS_CLASS[item.status || 'pending']}`}>
                      {item.status || 'pending'}
                    </span>
                  </td>
                  <td>{item.quantity}</td>
                  <td>₹{parseFloat(item.price).toLocaleString()}</td>
                  <td><strong>₹{parseFloat(item.subtotal).toLocaleString()}</strong></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

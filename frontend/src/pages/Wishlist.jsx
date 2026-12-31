import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import api from '../services/api';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';

export default function Wishlist() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [removingId, setRemovingId] = useState(null);
  const { addToCart } = useCart();
  const { user, refreshUser } = useAuth();
  const navigate = useNavigate();

  const loadWishlist = () => {
    setLoading(true);
    api
      .get('/auth/wishlist/')
      .then(res => {
        const list = Array.isArray(res.data) ? res.data : res.data.results || [];
        setItems(list);
      })
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (!user) {
      navigate('/login');
      return;
    }
    loadWishlist();
  }, [user]);

  const handleRemove = async productId => {
    setRemovingId(productId);
    try {
      await api.post('/auth/wishlist/', { product_id: productId });
      setItems(prev => prev.filter(p => p.id !== productId));
      if (refreshUser) refreshUser();
    } catch {
      // ignore error
    } finally {
      setRemovingId(null);
    }
  };

  const handleMoveToCart = async product => {
    addToCart(product);
    await handleRemove(product.id);
    navigate('/cart');
  };

  if (loading) {
    return <div className="loading container">Loading your wishlist...</div>;
  }

  return (
    <div className="container" style={{ maxWidth: '1040px' }}>
      {/* Header Bar */}
      <div
        className="flex-between"
        style={{
          marginBottom: 24,
          paddingBottom: 16,
          borderBottom: '1px solid var(--border)',
          flexWrap: 'wrap',
          gap: 12,
        }}
      >
        <div>
          <h1 className="page-title" style={{ margin: 0, display: 'flex', alignItems: 'center', gap: 10 }}>
            <span>My Wishlist</span>
            <span
              style={{
                fontSize: 13,
                fontWeight: 600,
                backgroundColor: 'rgba(59, 130, 246, 0.15)',
                color: '#60a5fa',
                padding: '3px 10px',
                borderRadius: 999,
              }}
            >
              {items.length} {items.length === 1 ? 'item' : 'items'}
            </span>
          </h1>
          <p className="text-muted" style={{ margin: '4px 0 0', fontSize: 13.5 }}>
            Products you have saved for later purchase
          </p>
        </div>

        <Link to="/products" className="btn btn-secondary btn-sm">
          ← Continue Shopping
        </Link>
      </div>
      {/* Empty State */}
      {items.length === 0 ? (
        <div
          className="card"
          style={{
            textAlign: 'center',
            padding: '64px 24px',
            display: 'flex',
            flexDirection: 'column',
            alignItems: 'center',
            gap: 12,
          }}
        >
          <div
            style={{
              width: 68,
              height: 68,
              borderRadius: '50%',
              backgroundColor: 'rgba(239, 68, 68, 0.12)',
              color: '#ef4444',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              marginBottom: 4,
            }}
          >
            <svg
              width="30"
              height="30"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
            </svg>
          </div>
          <h2 style={{ margin: 0, fontSize: 20 }}>Your Wishlist is Empty</h2>
          <p className="text-muted" style={{ maxWidth: 420, margin: '0 0 12px', fontSize: 14 }}>
            Save items that you like in your wishlist. Review them anytime and easily move them to your shopping cart.
          </p>
          <Link to="/products" className="btn btn-primary" style={{ padding: '10px 24px' }}>
            Explore Products
          </Link>
        </div>
      ) : (
        /* Amazon / Flipkart Horizontal Item Rows */
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {items.map(product => {
            const isOutOfStock = Number(product.stock) <= 0;
            const imageUrl = product.images?.length > 0 ? product.images[0].image : '';

            return (
              <div
                key={product.id}
                className="card"
                style={{
                  display: 'flex',
                  gap: 20,
                  padding: 20,
                  alignItems: 'center',
                  justifyContent: 'space-between',
                  flexWrap: 'wrap',
                }}
              >
                {/* Left: Product Thumbnail */}
                <Link
                  to={`/products/${product.id}`}
                  style={{
                    width: 130,
                    height: 130,
                    borderRadius: 10,
                    backgroundColor: imageUrl ? '#ffffff' : 'rgba(255, 255, 255, 0.04)',
                    padding: imageUrl ? 10 : 0,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    flexShrink: 0,
                    position: 'relative',
                    overflow: 'hidden',
                    textDecoration: 'none',
                  }}
                >
                  {imageUrl ? (
                    <img
                      src={imageUrl}
                      alt={product.name}
                      style={{
                        width: '100%',
                        height: '100%',
                        objectFit: 'contain',
                        filter: isOutOfStock ? 'grayscale(55%) opacity(0.75)' : 'none',
                      }}
                    />
                  ) : (
                    <span style={{ fontSize: 40, opacity: 0.6 }}>📦</span>
                  )}

                  {isOutOfStock && (
                    <span
                      style={{
                        position: 'absolute',
                        top: 6,
                        left: 6,
                        backgroundColor: '#dc2626',
                        color: '#ffffff',
                        fontSize: 9.5,
                        fontWeight: 700,
                        padding: '2px 6px',
                        borderRadius: 4,
                      }}
                    >
                      OUT OF STOCK
                    </span>
                  )}
                </Link>

                {/* Middle: Product Details */}
                <div style={{ flex: 1, minWidth: 220 }}>
                  <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 4 }}>
                    <span className="badge badge-delivered" style={{ fontSize: 11 }}>
                      {product.category_name}
                    </span>
                    <span style={{ fontSize: 12.5 }}>
                      ⭐ <strong>{product.avg_rating || 0}</strong>{' '}
                      <span className="text-muted">({product.review_count || 0})</span>
                    </span>
                  </div>

                  <Link
                    to={`/products/${product.id}`}
                    style={{ textDecoration: 'none', color: 'var(--text)' }}
                  >
                    <h3 style={{ margin: '4px 0', fontSize: 17 }}>{product.name}</h3>
                  </Link>

                  <p className="text-muted" style={{ fontSize: 13, margin: '2px 0 8px' }}>
                    Sold by: <b style={{ color: 'var(--text)' }}>{product.vendor_name}</b>
                  </p>

                  <div style={{ display: 'flex', alignItems: 'center', gap: 14, flexWrap: 'wrap' }}>
                    <span className="price" style={{ margin: 0, fontSize: 19 }}>
                      ₹{parseFloat(product.price).toLocaleString()}
                    </span>

                    {isOutOfStock ? (
                      <span style={{ fontSize: 12.5, fontWeight: 700, color: '#ef4444' }}>
                        Currently Out of Stock
                      </span>
                    ) : product.stock <= 5 ? (
                      <span style={{ fontSize: 12.5, fontWeight: 600, color: '#f59e0b' }}>
                        Only {product.stock} left in stock
                      </span>
                    ) : (
                      <span style={{ fontSize: 12.5, fontWeight: 600, color: '#22c55e' }}>
                        In Stock
                      </span>
                    )}
                  </div>
                </div>

                {/* Right: Action Buttons */}
                <div
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 8,
                    minWidth: 165,
                  }}
                >
                  {isOutOfStock ? (
                    <button
                      type="button"
                      disabled
                      className="btn btn-sm"
                      style={{
                        backgroundColor: 'rgba(239, 68, 68, 0.12)',
                        color: '#f87171',
                        cursor: 'not-allowed',
                        border: '1px solid rgba(239, 68, 68, 0.35)',
                        fontWeight: 600,
                      }}
                    >
                      Out of Stock
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="btn btn-primary btn-sm"
                      onClick={() => handleMoveToCart(product)}
                    >
                      Move to Cart
                    </button>
                  )}

                  <button
                    type="button"
                    className="btn btn-secondary btn-sm"
                    disabled={removingId === product.id}
                    onClick={() => handleRemove(product.id)}
                    style={{ color: '#f87171' }}
                  >
                    {removingId === product.id ? 'Removing...' : 'Remove'}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

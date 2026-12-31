import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';

export default function ProductCard({ product, onWishlistToggle }) {
  const { addToCart } = useCart();
  const { user } = useAuth();
  const [wishlisted, setWishlisted] = useState(
    Boolean(user?.wishlist_ids?.includes(product.id))
  );
  const [imgError, setImgError] = useState(false);

  useEffect(() => {
    setWishlisted(Boolean(user?.wishlist_ids?.includes(product.id)));
  }, [user, product.id]);

  const isOutOfStock = Number(product.stock) <= 0;
  const isBuyerOrGuest = !user || user.role === 'customer';
  const imageUrl = product.images?.length > 0 ? product.images[0].image : '';

  const toggleWishlist = async e => {
    e.preventDefault();
    e.stopPropagation();
    try {
      const res = await api.post('/auth/wishlist/', { product_id: product.id });
      setWishlisted(res.data.wishlisted);
      if (onWishlistToggle) onWishlistToggle(product.id, res.data.wishlisted);
    } catch {
      // ignore if unauthorized
    }
  };

  return (
    <Link
      to={`/products/${product.id}`}
      style={{
        textDecoration: 'none',
        color: 'inherit',
        display: 'block',
      }}
    >
      <div
        className="card"
        style={{
          cursor: 'pointer',
          height: '100%',
          position: 'relative',
          paddingTop: user?.role === 'customer' ? '36px' : undefined,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'space-between',
        }}
      >
        <div>
          {user?.role === 'customer' && (
            <button
              type="button"
              onClick={toggleWishlist}
              title={wishlisted ? 'Remove from Wishlist' : 'Add to Wishlist'}
              style={{
                position: 'absolute',
                top: 10,
                right: 12,
                background: 'none',
                border: 'none',
                padding: 4,
                cursor: 'pointer',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                zIndex: 2,
              }}
            >
              <svg
                width="18"
                height="18"
                viewBox="0 0 24 24"
                fill={wishlisted ? '#ef4444' : 'none'}
                stroke={wishlisted ? '#ef4444' : 'var(--text)'}
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z" />
              </svg>
            </button>
          )}

          {/* Product Image Container */}
          <div
            style={{
              position: 'relative',
              width: '100%',
              height: '220px',
              marginBottom: '12px',
              borderRadius: '8px',
              overflow: 'hidden',
              backgroundColor: imageUrl && !imgError ? '#ffffff' : 'rgba(255, 255, 255, 0.04)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              padding: imageUrl && !imgError ? '10px' : '0',
            }}
          >
            {imageUrl && !imgError ? (
              <img
                src={imageUrl}
                alt={product.name}
                onError={() => setImgError(true)}
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'contain',
                  filter: isOutOfStock ? 'grayscale(55%) opacity(0.75)' : 'none',
                }}
              />
            ) : (
              <span style={{ fontSize: '48px', opacity: 0.6 }}>📦</span>
            )}

            {isOutOfStock && (
              <span
                style={{
                  position: 'absolute',
                  top: 10,
                  left: 10,
                  backgroundColor: '#dc2626',
                  color: '#ffffff',
                  fontSize: '11px',
                  fontWeight: 700,
                  padding: '4px 10px',
                  borderRadius: '6px',
                  letterSpacing: '0.5px',
                  boxShadow: '0 2px 6px rgba(0,0,0,0.35)',
                }}
              >
                OUT OF STOCK
              </span>
            )}
          </div>

          <h3>{product.name}</h3>

          <p style={{ fontSize: 13, margin: '4px 0' }}>
            ⭐ <strong>{product.avg_rating || 0}</strong>{' '}
            <span className="text-muted">({product.review_count || 0})</span>
          </p>

          <p>{product.vendor_name}</p>
          <p>{product.category_name}</p>

          <div className="price">₹{parseFloat(product.price).toLocaleString()}</div>

          {/* Clean single-line availability status (no duplicate Out of Stock text for buyers) */}
          {!isOutOfStock ? (
            product.stock <= 5 ? (
              <p style={{ fontSize: 12, fontWeight: 600, color: '#f59e0b', margin: '4px 0' }}>
                Only {product.stock} left in stock
              </p>
            ) : (
              <p style={{ fontSize: 12, fontWeight: 600, color: '#22c55e', margin: '4px 0' }}>
                In Stock ({product.stock})
              </p>
            )
          ) : (
            !isBuyerOrGuest && (
              <p style={{ fontSize: 12, fontWeight: 700, color: '#ef4444', margin: '4px 0' }}>
                Out of Stock (0 units)
              </p>
            )
          )}
        </div>

        {isBuyerOrGuest && (
          isOutOfStock ? (
            <button
              type="button"
              disabled
              className="btn btn-sm"
              style={{
                marginTop: 12,
                width: '100%',
                backgroundColor: 'rgba(239, 68, 68, 0.12)',
                color: '#f87171',
                cursor: 'not-allowed',
                border: '1px solid rgba(239, 68, 68, 0.35)',
                fontWeight: 600,
              }}
              onClick={e => {
                e.preventDefault();
                e.stopPropagation();
              }}
            >
              Out of Stock
            </button>
          ) : (
            <button
              type="button"
              className="btn btn-primary btn-sm"
              style={{ marginTop: 12, width: '100%' }}
              onClick={e => {
                e.preventDefault();
                e.stopPropagation();
                addToCart(product);
              }}
            >
              Add to Cart
            </button>
          )
        )}
      </div>
    </Link>
  );
}

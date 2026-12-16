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

  useEffect(() => {
    setWishlisted(Boolean(user?.wishlist_ids?.includes(product.id)));
  }, [user, product.id]);

  const image =
    product.images?.length > 0
      ? product.images[0].image
      : '/placeholder-product.png';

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
          }}
         >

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
              transition: 'transform 0.15s ease',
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

        <div style={{ textAlign: 'center', padding: '8px 0 12px' }}>
          <img
            src={image}
            alt={product.name}
            className="product-image"
            style={{
              width: '100%',
              height: '220px',
              objectFit: 'cover',
              borderRadius: '8px',
            }}
          />
        </div>

        <h3>{product.name}</h3>

        <p style={{ fontSize: 13, margin: '4px 0' }}>
          ⭐ <strong>{product.avg_rating || 0}</strong>{' '}
          <span className="text-muted">({product.review_count || 0})</span>
        </p>

        <p>{product.vendor_name}</p>

        <p>{product.category_name}</p>

        <div className="price">₹{parseFloat(product.price).toLocaleString()}</div>

        <p style={{ fontSize: 12 }}>Stock: {product.stock}</p>

        {(!user || user.role === 'customer') && product.stock > 0 && (
          <button
            className="btn btn-primary btn-sm"
            style={{ marginTop: 10, width: '100%' }}
            onClick={e => {
              e.preventDefault();
              e.stopPropagation();
              addToCart(product);
            }}
          >
            Add to Cart
          </button>
        )}
      </div>
    </Link>
  );
}

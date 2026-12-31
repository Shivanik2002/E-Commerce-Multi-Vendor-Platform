import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import api from '../services/api';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';

export default function ProductDetail() {
  const { id } = useParams();

  const [product, setProduct] = useState(null);
  const [selectedImage, setSelectedImage] = useState('');
  const [imgError, setImgError] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [reviews, setReviews] = useState([]);
  const [rating, setRating] = useState(5);
  const [comment, setComment] = useState('');
  const [reviewError, setReviewError] = useState('');
  const [reviewSuccess, setReviewSuccess] = useState('');
  const [submittingReview, setSubmittingReview] = useState(false);

  const { addToCart } = useCart();
  const { user } = useAuth();
  const navigate = useNavigate();

  const loadProductAndReviews = () => {
    api
      .get(`/products/${id}/`)
      .then(response => {
        setProduct(response.data);
        if (response.data.images?.length > 0) {
          setSelectedImage(prev => prev || response.data.images[0].image);
        }
      })
      .catch(err => {
        setError(err.response?.data?.detail || 'Failed to load product.');
      })
      .finally(() => setLoading(false));

    api.get(`/reviews/?product=${id}`).then(r => {
      setReviews(Array.isArray(r.data) ? r.data : r.data.results || []);
    });
  };

  useEffect(() => {
    setLoading(true);
    setError('');
    setImgError(false);
    setSelectedImage('');
    loadProductAndReviews();
  }, [id]);

  const submitReview = async e => {
    e.preventDefault();
    setReviewError('');
    setReviewSuccess('');
    setSubmittingReview(true);
    try {
      await api.post('/reviews/', {
        product: Number(id),
        rating: Number(rating),
        comment,
      });
      setComment('');
      setRating(5);
      setReviewSuccess('Thank you! Your review has been posted.');
      loadProductAndReviews();
    } catch (err) {
      const d = err.response?.data;
      setReviewError(
        d?.non_field_errors?.[0] ||
          d?.detail ||
          'Unable to submit review.'
      );
    } finally {
      setSubmittingReview(false);
    }
  };

  if (loading) {
    return <div className="loading container">⏳ Loading product details...</div>;
  }

  if (error || !product) {
    return (
      <div className="container" style={{ maxWidth: '600px' }}>
        <button className="btn btn-secondary btn-sm" onClick={() => navigate('/products')}>
          ← Back to Marketplace
        </button>
        <div className="empty" style={{ marginTop: 24 }}>
          <h3>Unable to load product</h3>
          <p>{error || 'Product not found'}</p>
        </div>
      </div>
    );
  }

  const isOutOfStock = Number(product.stock) <= 0;

  return (
    <div className="container">
      <button
        className="btn btn-secondary btn-sm"
        style={{ marginBottom: 24 }}
        onClick={() => navigate(-1)}
      >
        ← Back
      </button>

      <div className="product-detail card" style={{ padding: '32px' }}>
        {/* Images Column */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <div
            className="product-img"
            style={{
              backgroundColor: selectedImage && !imgError ? '#ffffff' : 'rgba(255, 255, 255, 0.04)',
              borderRadius: '12px',
              padding: selectedImage && !imgError ? '16px' : '0',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              overflow: 'hidden',
            }}
          >
            {selectedImage && !imgError ? (
              <img
                src={selectedImage}
                alt={product.name}
                onError={() => setImgError(true)}
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'contain',
                  filter: isOutOfStock ? 'grayscale(45%) opacity(0.8)' : 'none',
                }}
              />
            ) : (
              <img
                src="/no-image.svg"
                alt="Image Not Available"
                style={{
                  width: '100%',
                  height: '100%',
                  objectFit: 'contain',
                  filter: isOutOfStock ? 'grayscale(45%) opacity(0.8)' : 'none',
                }}
              />

            )}
          </div>

          {product.images?.length > 1 && (
            <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
              {product.images.map(img => (
                <img
                  key={img.id}
                  src={img.image}
                  alt={product.name}
                  onClick={() => {
                    setImgError(false);
                    setSelectedImage(img.image);
                  }}
                  style={{
                    width: 72,
                    height: 72,
                    objectFit: 'contain',
                    backgroundColor: '#ffffff',
                    padding: '4px',
                    cursor: 'pointer',
                    borderRadius: '8px',
                    border:
                      selectedImage === img.image
                        ? '2px solid var(--primary)'
                        : '1px solid var(--border)',
                  }}
                />
              ))}
            </div>
          )}
        </div>

        {/* Info Column */}
        <div className="product-info">
          <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
            <span className="badge badge-delivered">{product.category_name}</span>
            {isOutOfStock && <span className="badge badge-cancelled">Out of Stock</span>}
          </div>

          <h1 style={{ marginTop: '12px' }}>{product.name}</h1>

          <p style={{ fontSize: '14px', margin: '6px 0' }}>
            ⭐ <strong>{product.avg_rating || 0} / 5</strong>{' '}
            <span className="text-muted">({product.review_count || 0} reviews)</span>
          </p>

          <p className="text-muted" style={{ fontSize: '14px' }}>
            Vendor Store: <b style={{ color: 'var(--text)' }}>{product.vendor_name}</b>
          </p>

          <div className="price">₹{parseFloat(product.price).toLocaleString()}</div>

          <div
            style={{
              background: 'rgba(255, 255, 255, 0.02)',
              border: '1px solid var(--border)',
              borderRadius: '8px',
              padding: '16px',
              margin: '12px 0 16px',
              fontSize: '14.5px',
              lineHeight: '1.6',
              color: 'var(--muted)',
            }}
          >
            {product.description || <span style={{ fontStyle: 'italic' }}>No description provided.</span>}
          </div>

          {!isOutOfStock && (
            product.stock <= 5 ? (
              <p style={{ fontSize: '14px', fontWeight: 600, color: '#f59e0b', marginBottom: '20px' }}>
                Only {product.stock} left in stock — order soon!
              </p>
            ) : (
              <p style={{ fontSize: '14px', fontWeight: 600, color: '#22c55e', marginBottom: '20px' }}>
                In Stock ({product.stock} available)
              </p>
            )
          )}

          {(!user || user.role === 'customer') && (
            isOutOfStock ? (
              <button
                type="button"
                disabled
                className="btn"
                style={{
                  padding: '14px 28px',
                  fontSize: '15px',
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
                className="btn btn-primary"
                style={{ padding: '16px 32px', fontSize: '15px' }}
                onClick={() => {
                  addToCart(product);
                  navigate('/cart');
                }}
              >
                🛒 Add to Shopping Cart
              </button>
            )
          )}
        </div>
      </div>

      {/* Reviews & Ratings Section */}
      <div className="card" style={{ marginTop: 32, padding: 28 }}>
        <h2 style={{ marginBottom: 16 }}>
          Customer Reviews ({product.review_count || 0})
        </h2>

        {user?.role === 'customer' && (
          <form onSubmit={submitReview} style={{ marginBottom: 28, paddingBottom: 24, borderBottom: '1px solid var(--border)' }}>
            <h4 style={{ marginBottom: 12 }}>Write a Review</h4>
            {reviewError && <div className="alert alert-error">{reviewError}</div>}
            {reviewSuccess && <div className="alert alert-success">{reviewSuccess}</div>}

            <div className="form-group" style={{ maxWidth: 220 }}>
              <label>Rating</label>
              <select className="input" value={rating} onChange={e => setRating(e.target.value)}>
                <option value={5}>★★★★★ (5 - Excellent)</option>
                <option value={4}>★★★★☆ (4 - Good)</option>
                <option value={3}>★★★☆☆ (3 - Average)</option>
                <option value={2}>★★☆☆☆ (2 - Fair)</option>
                <option value={1}>★☆☆☆☆ (1 - Poor)</option>
              </select>
            </div>

            <div className="form-group">
              <label>Comment</label>
              <textarea
                className="input"
                rows={3}
                placeholder="Share your experience with this product..."
                value={comment}
                onChange={e => setComment(e.target.value)}
              />
            </div>
            <button className="btn btn-primary btn-sm" disabled={submittingReview}>
              {submittingReview ? 'Submitting...' : 'Submit Review'}
            </button>
          </form>
        )}

        {reviews.length === 0 ? (
          <p className="text-muted">No reviews yet. Be the first verified buyer to review this product!</p>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
            {reviews.map(r => (
              <div key={r.id} style={{ padding: 16, borderRadius: 8, background: 'rgba(255,255,255,0.02)', border: '1px solid var(--border)' }}>
                <div className="flex-between" style={{ marginBottom: 6 }}>
                  <strong>{r.customer_name}</strong>
                  <span style={{ color: '#facc15' }}>{'★'.repeat(r.rating)}{'☆'.repeat(5 - r.rating)}</span>
                </div>
                <p style={{ margin: 0, fontSize: 14 }}>{r.comment}</p>
                <small className="text-muted">{new Date(r.created_at).toLocaleDateString()}</small>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

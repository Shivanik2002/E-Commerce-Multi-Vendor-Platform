import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../services/api';
import ProductCard from '../components/ProductCard';

export default function Wishlist() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .get('/auth/wishlist/')
      .then(r => setItems(Array.isArray(r.data) ? r.data : r.data.results || []))
      .finally(() => setLoading(false));
  }, []);

  const handleToggle = (productId, isWishlisted) => {
    if (!isWishlisted) {
      setItems(prev => prev.filter(p => p.id !== productId));
    }
  };

  if (loading) return <div className="loading container">Loading wishlist...</div>;

  return (
    <div className="container">
      <h1 className="page-title">❤️ My Wishlist</h1>

      {items.length === 0 ? (
        <div className="empty">
          <h3>Your wishlist is empty</h3>
          <p>Tap the heart icon on any product to save it here for later.</p>
          <Link to="/products" className="btn btn-primary" style={{ marginTop: 16 }}>
            Browse Products
          </Link>
        </div>
      ) : (
        <div className="grid-3">
          {items.map(product => (
            <ProductCard key={product.id} product={product} onWishlistToggle={handleToggle} />
          ))}
        </div>
      )}
    </div>
  );
}

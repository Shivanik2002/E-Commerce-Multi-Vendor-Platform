import { useEffect, useState } from 'react';
import { useLocation, Link } from 'react-router-dom';
import api from '../services/api';
import ProductCard from '../components/ProductCard';

export default function ProductList() {
  const [products,   setProducts]   = useState([]);
  const [categories, setCategories] = useState([]);
  const [search,     setSearch]     = useState('');
  const [category,   setCategory]   = useState('');
  const [ordering,   setOrdering]   = useState('-created_at');
  const [loading,    setLoading]    = useState(false);
  const [vendorName, setVendorName] = useState('');
  const [page,       setPage]       = useState(1);
  const [count,      setCount]      = useState(0);
  const [hasNext,    setHasNext]    = useState(false);
  const [hasPrev,    setHasPrev]    = useState(false);

  const { search: urlSearch } = useLocation();
  const queryParams = new URLSearchParams(urlSearch);
  const vendorParam = queryParams.get('vendor');

  useEffect(() => {
    api.get('/products/categories/').then(r => setCategories(Array.isArray(r.data) ? r.data : r.data.results || []));
  }, []);

  useEffect(() => {
    if (vendorParam) {
      api.get(`/vendors/${vendorParam}/`)
        .then(res => setVendorName(res.data.shop_name))
        .catch(() => setVendorName('Vendor Store'));
    } else {
      setVendorName('');
    }
  }, [vendorParam]);

  useEffect(() => {
    setPage(1);
  }, [search, category, vendorParam, ordering]);

  useEffect(() => {
    setLoading(true);
    const params = new URLSearchParams();
    params.append('page', page);
    if (ordering)    params.append('ordering', ordering);
    if (search)      params.append('search', search);
    if (category)    params.append('category', category);
    if (vendorParam) params.append('vendor', vendorParam);

    api.get(`/products/?${params}`).then(r => {
      if (Array.isArray(r.data)) {
        setProducts(r.data);
        setCount(r.data.length);
        setHasNext(false);
        setHasPrev(false);
      } else {
        setProducts(r.data.results || []);
        setCount(r.data.count || 0);
        setHasNext(Boolean(r.data.next));
        setHasPrev(Boolean(r.data.previous));
      }
    }).finally(() => setLoading(false));
  }, [search, category, vendorParam, page, ordering]);

  return (
    <div className="container">
      <h1 className="page-title">
        {vendorName ? `🛒 Products from ${vendorName}` : 'Marketplace'}
      </h1>

      {vendorName && (
        <div style={{ marginBottom: '20px' }}>
          <Link to="/products" className="btn btn-secondary btn-sm" onClick={() => { setSearch(''); setCategory(''); setOrdering('-created_at'); }}>
            ← View All Shops
          </Link>
        </div>
      )}

      <div className="pill-scroll">
        <button
          className={`pill ${category === '' ? 'active' : ''}`}
          onClick={() => setCategory('')}
        >
          All Categories
        </button>
        {categories.map(c => (
          <button
            key={c.id}
            className={`pill ${category === c.slug ? 'active' : ''}`}
            onClick={() => setCategory(c.slug)}
          >
            {c.name}
          </button>
        ))}
      </div>

      <div className="search-bar" style={{ marginBottom: '32px' }}>
        <input
          className="input"
          placeholder="🔍 Search products by name or details..."
          value={search}
          onChange={e => setSearch(e.target.value)}
          style={{ flex: 1, minWidth: '260px' }}
        />
        <select
          className="input"
          value={ordering}
          onChange={e => setOrdering(e.target.value)}
          style={{ minWidth: '180px' }}
          aria-label="Sort products"
        >
          <option value="-created_at">Sort: Newest First</option>
          <option value="price">Price: Low to High</option>
          <option value="-price">Price: High to Low</option>
        </select>
        {(search || category || vendorParam || ordering !== '-created_at') && (
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => { setSearch(''); setCategory(''); setOrdering('-created_at'); }}
          >
            Reset Filters
          </button>
        )}
      </div>

      {loading ? (
        <div className="loading">
          ⏳ Loading marketplace products...
        </div>
      ) : products.length === 0 ? (
        <div className="empty">
          <h3>No products found</h3>
          <p>Try entering a different query or browsing a different category.</p>
        </div>
      ) : (
        <>
          <div className="grid-3">
            {products.map(p => (
              <ProductCard key={p.id} product={p} />
            ))}
          </div>

          {(hasPrev || hasNext) && (
            <div className="flex-between" style={{ marginTop: '32px', paddingTop: '16px', borderTop: '1px solid var(--border)' }}>
              <button
                className="btn btn-secondary"
                disabled={!hasPrev}
                onClick={() => setPage(p => Math.max(1, p - 1))}
              >
                ← Previous
              </button>
              <span className="text-muted">Page {page} ({count} total products)</span>
              <button
                className="btn btn-secondary"
                disabled={!hasNext}
                onClick={() => setPage(p => p + 1)}
              >
                Next →
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}

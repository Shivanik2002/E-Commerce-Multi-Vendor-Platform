import { useEffect, useState } from 'react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';

const EMPTY_FORM = {
  name: '',
  description: '',
  price: '',
  stock: '',
  category: '',
  images: [],
  is_active: true,
};

export default function VendorProducts() {
  const { user } = useAuth();
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [editing, setEditing] = useState(null);
  const [existingImages, setExistingImages] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');

  const isUnapproved = user?.role === 'vendor' && user?.is_approved === false;

  const load = () =>
    api.get('/products/').then((r) => setProducts(Array.isArray(r.data) ? r.data : r.data.results || []));

  useEffect(() => {
    if (isUnapproved) return;
    load();
    api
      .get('/products/categories/')
      .then(r => setCategories(Array.isArray(r.data) ? r.data : r.data.results || []));
  }, [isUnapproved]);

  if (isUnapproved) {
    return (
      <div className="container" style={{ maxWidth: 600, marginTop: 60, textAlign: 'center' }}>
        <div className="card" style={{ padding: 40 }}>
          <div style={{ fontSize: 48, marginBottom: 16 }}>⏳</div>
          <h2>Your Store is Pending Admin Approval</h2>
          <p className="text-muted" style={{ marginTop: 12 }}>
            You cannot list or manage products until an administrator approves{' '}
            <strong>{user.shop_name || 'your store'}</strong>.
          </p>
        </div>
      </div>
    );
  }

  const reloadImages = () => {
    if (!editing) return;
    api.get(`/products/${editing}/`).then((r) => setExistingImages(r.data.images || []));
  };

  const openAdd = () => {
    setForm(EMPTY_FORM);
    setEditing(null);
    setExistingImages([]);
    setShowForm(true);
    setError('');
  };

  const openEdit = (p) => {
    setForm({
      name: p.name,
      description: p.description,
      price: p.price,
      stock: p.stock,
      category: p.category,
      images: [],
      is_active: p.is_active ?? true,
    });
    setEditing(p.id);
    setExistingImages(p.images || []);
    setShowForm(true);
    setError('');
  };

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      const formData = new FormData();
      formData.append('name', form.name);
      formData.append('description', form.description);
      formData.append('price', form.price);
      formData.append('stock', form.stock);
      formData.append('category', form.category);
      formData.append('is_active', form.is_active);

      if (editing) {
        await api.put(`/products/${editing}/`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
        for (const image of form.images) {
          const imgData = new FormData();
          imgData.append('image', image);
          await api.post(`/products/${editing}/add-image/`, imgData, {
            headers: { 'Content-Type': 'multipart/form-data' },
          });
        }
      } else {
        form.images.forEach((image) => {
          formData.append('images', image);
        });
        await api.post('/products/', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
      }

      setShowForm(false);
      load();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
          JSON.stringify(err.response?.data) ||
          'Failed to save product.'
      );
    } finally {
      setLoading(false);
    }
  };

  const del = async (id) => {
    if (!confirm('Delete this product?')) return;
    await api.delete(`/products/${id}/`);
    load();
  };

  const filteredProducts = products.filter((p) => {
    const term = search.toLowerCase();
    const matchesSearch = (p.name || '').toLowerCase().includes(term);
    const matchesCategory = categoryFilter === '' || String(p.category) === categoryFilter;
    return matchesSearch && matchesCategory;
  });

  return (
    <div className="container">
      <div className="flex-between">
        <h1 className="page-title" style={{ margin: 0 }}>My Products</h1>
        <button className="btn btn-primary" onClick={openAdd}>+ Add Product</button>
      </div>

      {showForm && (
        <div className="card" style={{ marginBottom: 20, marginTop: 16 }}>
          <h3 style={{ marginBottom: 16 }}>{editing ? 'Edit Product' : 'Add New Product'}</h3>
          {error && <div className="alert alert-error">{error}</div>}
          <form onSubmit={submit}>
            <div className="grid-2-col">
              <div className="form-group">
                <label>Product Name</label>
                <input className="input" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div className="form-group">
                <label>Category</label>
                <select className="input" required value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                  <option value="">Select Category</option>
                  {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              </div>
              <div className="form-group">
                <label>Price (₹)</label>
                <input className="input" type="number" min="0" step="0.01" required value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} />
              </div>
              <div className="form-group">
                <label>Stock</label>
                <input className="input" type="number" min="0" required value={form.stock} onChange={(e) => setForm({ ...form, stock: e.target.value })} />
              </div>
            </div>

            <div className="form-group">
              <label>Description</label>
              <textarea className="input" rows={3} required value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
            </div>

            <div className="form-group">
              <label>
                <input
                  type="checkbox"
                  checked={form.is_active}
                  onChange={(e) => setForm({ ...form, is_active: e.target.checked })}
                />{' '}
                Active (visible in the store)
              </label>
            </div>

            {editing && existingImages.length > 0 && (
              <div className="form-group">
                <label>Existing Images</label>
                <div className="flex-gap">
                  {existingImages.map((img) => (
                    <div key={img.id} style={{ textAlign: 'center' }}>
                      <img
                        src={img.image}
                        alt=""
                        style={{
                          width: 60,
                          height: 60,
                          objectFit: 'cover',
                          borderRadius: 8,
                          border: img.is_primary ? '2px solid green' : '1px solid #ccc',
                        }}
                      />
                      <div style={{ marginTop: 4 }}>
                        <button
                          type="button"
                          className="btn btn-sm"
                          onClick={async () => {
                            await api.patch(`/products/${editing}/images/${img.id}/primary/`);
                            reloadImages();
                            load();
                          }}
                        >
                          {img.is_primary ? 'Primary ✓' : 'Primary'}
                        </button>{' '}
                        <button
                          type="button"
                          className="btn btn-danger btn-sm"
                          onClick={async () => {
                            await api.delete(`/products/${editing}/images/${img.id}/`);
                            reloadImages();
                            load();
                          }}
                        >
                          ✕
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="form-group">
              <label>{editing ? 'Add More Images' : 'Product Images'}</label>
              <input
                type="file"
                multiple
                accept="image/*"
                onChange={(e) =>
                  setForm({
                    ...form,
                    images: Array.from(e.target.files),
                  })
                }
              />
            </div>

            <div className="flex-gap" style={{ marginTop: 8 }}>
              <button className="btn btn-primary" disabled={loading}>{loading ? 'Saving...' : 'Save Product'}</button>
              <button type="button" className="btn btn-secondary" onClick={() => setShowForm(false)}>Cancel</button>
            </div>
          </form>
        </div>
      )}

      <div className="flex-gap" style={{ marginBottom: '20px', marginTop: '20px' }}>
        <input
          className="input"
          placeholder="Search products by name..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{ flex: 1, minWidth: '200px' }}
        />
        <select
          className="input"
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          style={{ minWidth: '150px' }}
        >
          <option value="">All Categories</option>
          {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
      </div>

      <div className="card" style={{ padding: 0 }}>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Image</th>
                <th>Name</th>
                <th>Category</th>
                <th>Price</th>
                <th>Stock</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredProducts.length === 0 ? (
                <tr><td colSpan={7} style={{ textAlign: "center", color: "var(--muted)", padding: 24 }}>No products matched your search/filter.</td></tr>
              ) : (
                filteredProducts.map((p) => (
                  <tr key={p.id}>
                    <td>
                      {p.images?.length > 0 ? (
                        <img
                          src={p.images[0].image}
                          alt={p.name}
                          style={{ width: 60, height: 60, objectFit: "cover", borderRadius: 8 }}
                        />
                      ) : (
                        "No Image"
                      )}
                    </td>
                    <td><b>{p.name}</b></td>
                    <td>{p.category_name}</td>
                    <td>₹{parseFloat(p.price).toLocaleString()}</td>
                    <td>{p.stock}</td>
                    <td>{p.is_active ? "Active" : "Hidden"}</td>
                    <td>
                      <div className="flex-gap">
                        <button className="btn btn-secondary btn-sm" onClick={() => openEdit(p)}>Edit</button>
                        <button className="btn btn-danger btn-sm" onClick={() => del(p.id)}>Delete</button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

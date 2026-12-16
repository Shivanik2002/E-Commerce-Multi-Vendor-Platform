import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import api from '../services/api';

export default function Register() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    username: '',
    email: '',
    password: '',
    role: 'customer',
    shop_name: '',
    description: '',
  });
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const submit = async e => {
    e.preventDefault();
    setError('');
    setSuccess('');

    if (!form.username.trim()) {
      setError('Username is required.');
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
      setError('Please enter a valid email address.');
      return;
    }
    if (form.password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }
    if (form.role === 'vendor' && !form.shop_name.trim()) {
      setError('Shop name is required for vendors.');
      return;
    }

    setLoading(true);
    try {
      await api.post('/auth/register/', form);
      setSuccess('Registration successful! Please login.');
      setTimeout(() => navigate('/login'), 1500);
    } catch (err) {
      const d = err.response?.data;
      setError(
        d?.shop_name?.[0] ||
          d?.email?.[0] ||
          d?.username?.[0] ||
          'Registration failed.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="container"
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        minHeight: 'calc(100vh - 180px)',
      }}
    >
      <form className="form-card" onSubmit={submit} noValidate style={{ width: '100%' }}>
        <h1>Sign Up</h1>
        {error && <div className="alert alert-error">{error}</div>}
        {success && <div className="alert alert-success">{success}</div>}

        <div className="form-group">
          <label>Username</label>
          <input
            className="input"
            required
            placeholder="johndoe"
            value={form.username}
            onChange={e => setForm({ ...form, username: e.target.value })}
          />
        </div>

        <div className="form-group">
          <label>Email Address</label>
          <input
            className="input"
            type="email"
            required
            placeholder="john@example.com"
            value={form.email}
            onChange={e => setForm({ ...form, email: e.target.value })}
          />
        </div>

        <div className="form-group">
          <label>Password</label>
          <div style={{ position: 'relative' }}>
            <input
              className="input"
              type={showPassword ? 'text' : 'password'}
              required
              minLength={8}
              placeholder="Minimum 8 characters"
              value={form.password}
              onChange={e => setForm({ ...form, password: e.target.value })}
              style={{ paddingRight: '48px' }}
            />
            <button
              type="button"
              className="password-toggle-btn"
              onClick={() => setShowPassword(!showPassword)}
              title={showPassword ? 'Hide Password' : 'Show Password'}
            >
              {showPassword ? '🙈' : '👁️'}
            </button>
          </div>
        </div>

        <div className="form-group">
          <label>Register As</label>
          <select
            className="input"
            value={form.role}
            onChange={e => setForm({ ...form, role: e.target.value })}
          >
            <option value="customer">🛍️ Customer (Browse and Buy)</option>
            <option value="vendor">🏪 Vendor (Sell Products)</option>
          </select>
        </div>

        {form.role === 'vendor' && (
          <>
            <div className="form-group">
              <label>Shop Name *</label>
              <input
                className="input"
                required
                placeholder="e.g., Tech World Store"
                value={form.shop_name}
                onChange={e => setForm({ ...form, shop_name: e.target.value })}
              />
            </div>
            <div className="form-group">
              <label>Shop Description</label>
              <textarea
                className="input"
                rows={2}
                placeholder="Briefly describe what you sell..."
                value={form.description}
                onChange={e => setForm({ ...form, description: e.target.value })}
              />
            </div>
          </>
        )}

        <button className="btn btn-primary btn-block" disabled={loading} style={{ marginTop: '16px' }}>
          {loading ? '📝 Creating Account...' : 'Sign Up'}
        </button>

        <p className="text-muted" style={{ textAlign: 'center', marginTop: 20 }}>
          Already have an account?{' '}
          <Link to="/login" style={{ color: 'var(--primary)', fontWeight: '600' }}>
            Log In
          </Link>
        </p>
      </form>
    </div>
  );
}

import { useState } from 'react';
import { Link } from 'react-router-dom';
import api from '../services/api';

export default function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [devLink, setDevLink] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async e => {
    e.preventDefault();
    setError('');
    setMessage('');
    setDevLink('');
    if (!email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
      setError('Please enter a valid email address.');
      return;
    }
    setLoading(true);
    try {
      const res = await api.post('/auth/password-reset/', { email });
      setMessage(res.data.detail);
      if (res.data.dev_reset_path) setDevLink(res.data.dev_reset_path);
    } catch {
      setError('Something went wrong. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container" style={{ display: 'flex', justifyContent: 'center', marginTop: 60 }}>
      <form className="form-card" onSubmit={submit} noValidate style={{ width: '100%' }}>
        <h1>Forgot Password</h1>
        <p className="text-muted" style={{ marginBottom: 16 }}>
          Enter your registered email to receive a password reset link.
        </p>
        {error && <div className="alert alert-error">{error}</div>}
        {message && (
          <div className="alert alert-success">
            <p style={{ margin: 0 }}>{message}</p>
            {devLink && (
              <p style={{ marginTop: 8, marginBottom: 0 }}>
                <Link to={devLink} style={{ fontWeight: 700, textDecoration: 'underline' }}>
                  Click here to reset password now →
                </Link>
              </p>
            )}
          </div>
        )}
        <div className="form-group">
          <label>Email Address</label>
          <input
            className="input"
            type="email"
            placeholder="name@example.com"
            value={email}
            onChange={e => setEmail(e.target.value)}
          />
        </div>
        <button className="btn btn-primary btn-block" disabled={loading}>
          {loading ? 'Sending...' : 'Send Reset Link'}
        </button>
        <p className="text-muted" style={{ textAlign: 'center', marginTop: 16 }}>
          <Link to="/login" style={{ color: 'var(--primary)' }}>← Back to Login</Link>
        </p>
      </form>
    </div>
  );
}

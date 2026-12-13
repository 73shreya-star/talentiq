import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import FormField from '../../components/common/FormField.jsx';
import { useAuth } from '../../hooks/useAuth.js';
import { ApiError } from '../../services/api.js';
import { dashboardPathFor } from '../../utils/routes.js';
import { validateLogin } from './validation.js';

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [values, setValues] = useState({ email: '', password: '' });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (event) => {
    const { name, value } = event.target;
    setValues((current) => ({ ...current, [name]: value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setServerError('');
    const found = validateLogin(values);
    setErrors(found);
    if (Object.keys(found).length > 0) return;

    setSubmitting(true);
    try {
      const user = await login(values.email.trim(), values.password);
      navigate(dashboardPathFor(user.role), { replace: true });
    } catch (err) {
      setServerError(
        err instanceof ApiError ? err.message : 'Could not reach the server. Check your connection and try again.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="auth">
      <div className="auth__card">
        <h1>Welcome back</h1>
        <p className="auth__sub">Log in to your TalentIQ account.</p>

        {serverError && <div role="alert" className="auth__alert">{serverError}</div>}

        <form onSubmit={handleSubmit} noValidate>
          <FormField
            id="email"
            name="email"
            type="email"
            label="Email"
            autoComplete="email"
            value={values.email}
            onChange={handleChange}
            error={errors.email}
          />
          <FormField
            id="password"
            name="password"
            type="password"
            label="Password"
            autoComplete="current-password"
            value={values.password}
            onChange={handleChange}
            error={errors.password}
          />
          <button className="btn btn--primary auth__submit" type="submit" disabled={submitting}>
            {submitting ? 'Logging in…' : 'Log in'}
          </button>
        </form>

        <p className="auth__switch">
          New to TalentIQ? <Link to="/role">Create an account</Link>
        </p>
      </div>
    </section>
  );
}

import { useState } from 'react';
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom';
import FormField from '../../components/common/FormField.jsx';
import { useAuth } from '../../hooks/useAuth.js';
import { ApiError } from '../../services/api.js';
import { dashboardPathFor } from '../../utils/routes.js';
import { validateRegister } from './validation.js';

const EMPTY_VALUES = {
  full_name: '',
  email: '',
  password: '',
  confirm: '',
  company_name: '',
  job_title: '',
};

export default function RegisterPage() {
  const [params] = useSearchParams();
  const role = params.get('role');
  const { register } = useAuth();
  const navigate = useNavigate();

  const [values, setValues] = useState(EMPTY_VALUES);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  // Without a valid role there is nothing to register as, so send the user back to choose one.
  if (role !== 'hr' && role !== 'candidate') {
    return <Navigate to="/role" replace />;
  }

  const handleChange = (event) => {
    const { name, value } = event.target;
    setValues((current) => ({ ...current, [name]: value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setServerError('');
    const found = validateRegister(values, role);
    setErrors(found);
    if (Object.keys(found).length > 0) return;

    const payload = {
      full_name: values.full_name.trim(),
      email: values.email.trim(),
      password: values.password,
      role,
    };
    if (role === 'hr') {
      payload.company_name = values.company_name.trim();
      if (values.job_title.trim()) payload.job_title = values.job_title.trim();
    }

    setSubmitting(true);
    try {
      const user = await register(payload);
      navigate(dashboardPathFor(user.role), { replace: true });
    } catch (err) {
      if (err instanceof ApiError && err.data?.errors) {
        // Show the server's field errors next to the matching inputs.
        const fieldErrors = {};
        for (const [field, message] of Object.entries(err.data.errors)) {
          fieldErrors[field] = Array.isArray(message) ? message.join(' ') : message;
        }
        setErrors(fieldErrors);
      }
      setServerError(
        err instanceof ApiError ? err.message : 'Could not reach the server. Check your connection and try again.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  const isHR = role === 'hr';

  return (
    <section className="auth">
      <div className="auth__card">
        <p className="auth__eyebrow">{isHR ? 'Recruiter account' : 'Job seeker account'}</p>
        <h1>Create your account</h1>

        {serverError && <div role="alert" className="auth__alert">{serverError}</div>}

        <form onSubmit={handleSubmit} noValidate>
          <FormField id="full_name" name="full_name" label="Full name" autoComplete="name"
            value={values.full_name} onChange={handleChange} error={errors.full_name} />
          <FormField id="email" name="email" type="email" label="Email" autoComplete="email"
            value={values.email} onChange={handleChange} error={errors.email} />
          {isHR && (
            <FormField id="company_name" name="company_name" label="Company name" autoComplete="organization"
              value={values.company_name} onChange={handleChange} error={errors.company_name} />
          )}
          {isHR && (
            <FormField id="job_title" name="job_title" label="Your job title (optional)" autoComplete="organization-title"
              value={values.job_title} onChange={handleChange} error={errors.job_title} />
          )}
          <FormField id="password" name="password" type="password" label="Password" autoComplete="new-password"
            value={values.password} onChange={handleChange} error={errors.password} />
          <FormField id="confirm" name="confirm" type="password" label="Confirm password" autoComplete="new-password"
            value={values.confirm} onChange={handleChange} error={errors.confirm} />

          <button className="btn btn--primary auth__submit" type="submit" disabled={submitting}>
            {submitting ? 'Creating account…' : 'Create account'}
          </button>
        </form>

        <p className="auth__switch">
          Already have an account? <Link to="/login">Log in</Link>
        </p>
      </div>
    </section>
  );
}

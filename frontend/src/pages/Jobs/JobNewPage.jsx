import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import FormField from '../../components/common/FormField.jsx';
import { ApiError } from '../../services/api.js';
import { useAuth } from '../../hooks/useAuth.js';
import { dashboardPathFor } from '../../utils/routes.js';
import { createJob } from '../../services/jobService.js';

export default function JobNewPage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [values, setValues] = useState({ title: '', company: '', text: '', extra: '' });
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
    const found = {};
    if (values.title.trim().length < 2) found.title = 'Enter a job title.';
    if (values.text.trim().length < 30) found.text = 'Paste the full job description (at least 30 characters).';
    setErrors(found);
    if (Object.keys(found).length) return;

    const extra_skills = values.extra
      .split(',')
      .map((skill) => skill.trim())
      .filter(Boolean);

    setSubmitting(true);
    try {
      const job = await createJob({
        title: values.title.trim(),
        company: values.company.trim() || undefined,
        text: values.text.trim(),
        extra_skills,
      });
      navigate(`/jobs/${job.id}`);
    } catch (err) {
      if (err instanceof ApiError && err.data?.errors) {
        const fieldErrors = {};
        for (const [field, message] of Object.entries(err.data.errors)) {
          fieldErrors[field] = Array.isArray(message) ? message.join(' ') : message;
        }
        setErrors(fieldErrors);
      }
      setServerError(err instanceof ApiError ? err.message : 'Could not save the job description.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="resume-page">
      <header className="resume-page__header">
        <div>
          <h1>New job description</h1>
          <p className="resume-page__sub">
            Paste the job description. We'll find the skills it asks for, then compare resumes against it.
          </p>
        </div>
      </header>

      {serverError && <div role="alert" className="auth__alert">{serverError}</div>}

      <form className="resume-card" onSubmit={handleSubmit} noValidate>
        <FormField id="title" name="title" label="Job title" value={values.title}
          onChange={handleChange} error={errors.title} />
        <FormField id="company" name="company" label="Company (optional)" value={values.company}
          onChange={handleChange} error={errors.company} />

        <div className="form-field">
          <label htmlFor="text">Job description</label>
          <textarea id="text" name="text" className={`textarea ${errors.text ? 'input--error' : ''}`}
            rows={10} value={values.text} onChange={handleChange} aria-invalid={Boolean(errors.text)} />
          {errors.text && <p className="form-error">{errors.text}</p>}
        </div>

        <FormField id="extra" name="extra" label="Other skills the role needs (optional, comma separated)"
          placeholder="e.g. Kubernetes, Kafka" value={values.extra} onChange={handleChange} error={errors.extra_skills} />

        <button type="submit" className="btn btn--primary" disabled={submitting}>
          {submitting ? 'Saving…' : user.role === 'candidate' ? 'Save and analyse my resume' : 'Save and choose resumes'}
        </button>
        <Link to={dashboardPathFor(user.role)} className="muted">Cancel</Link>
      </form>
    </section>
  );
}

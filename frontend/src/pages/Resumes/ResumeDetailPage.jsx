import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ApiError } from '../../services/api.js';
import { deleteResume, getResume } from '../../services/resumeService.js';

function Section({ title, items }) {
  return (
    <div className="resume-card">
      <h2>{title}</h2>
      {items && items.length > 0 ? (
        <ul className="detail-list">
          {items.map((item) => <li key={item}>{item}</li>)}
        </ul>
      ) : (
        <p className="muted">Not found in this resume.</p>
      )}
    </div>
  );
}

export default function ResumeDetailPage() {
  const { resumeId } = useParams();
  const navigate = useNavigate();
  const [resume, setResume] = useState(null);
  const [error, setError] = useState('');
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    let active = true;
    getResume(resumeId)
      .then((item) => active && setResume(item))
      .catch((err) => active && setError(err instanceof ApiError ? err.message : 'Could not load this resume.'));
    return () => { active = false; };
  }, [resumeId]);

  const handleDelete = async () => {
    if (!window.confirm('Delete this resume? This cannot be undone.')) return;
    setDeleting(true);
    try {
      await deleteResume(resumeId);
      navigate('/resumes', { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not delete this resume.');
      setDeleting(false);
    }
  };

  if (error) return <section className="resume-page"><div role="alert" className="auth__alert">{error}</div><Link to="/resumes">Back to resumes</Link></section>;
  if (!resume) return <p className="page-loading">Loading…</p>;

  const parsed = resume.parsed;
  const contact = parsed?.contact || {};
  const technical = parsed?.skills?.technical || [];
  const soft = parsed?.skills?.soft || [];

  return (
    <section className="resume-page">
      <header className="resume-page__header">
        <div>
          <Link to="/resumes" className="muted">← All resumes</Link>
          <h1>{contact.name || resume.original_filename}</h1>
          <p className="resume-page__sub">{resume.original_filename} · {resume.file_type.toUpperCase()}</p>
        </div>
        <button type="button" className="btn btn--outline btn--sm" onClick={handleDelete} disabled={deleting}>
          {deleting ? 'Deleting…' : 'Delete resume'}
        </button>
      </header>

      {resume.parse_status === 'failed' && (
        <div role="alert" className="auth__alert">This file was saved but could not be read: {resume.parse_error}</div>
      )}

      {parsed && (
        <>
          {parsed.warnings.length > 0 && (
            <div className="resume-card">
              <h2>Things to check</h2>
              <ul className="detail-list">{parsed.warnings.map((w) => <li key={w}>{w}</li>)}</ul>
            </div>
          )}

          <div className="resume-card">
            <h2>Contact</h2>
            <p>Email: {contact.email || <span className="muted">not found</span>}</p>
            <p>Phone: {contact.phone || <span className="muted">not found</span>}</p>
          </div>

          <div className="resume-card">
            <h2>Skills</h2>
            <p><strong>Technical:</strong> {technical.length ? technical.join(', ') : <span className="muted">none from the built-in list</span>}</p>
            <p><strong>Soft:</strong> {soft.length ? soft.join(', ') : <span className="muted">none from the built-in list</span>}</p>
          </div>

          <Section title="Education" items={parsed.education} />
          <Section title="Experience" items={parsed.experience} />
          <Section title="Projects" items={parsed.projects} />
          <Section title="Certifications" items={parsed.certifications} />
        </>
      )}
    </section>
  );
}

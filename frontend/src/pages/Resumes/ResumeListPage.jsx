import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth.js';
import { ApiError } from '../../services/api.js';
import { deleteResume, listResumes } from '../../services/resumeService.js';

function allSkills(resume) {
  const skills = resume.parsed?.skills;
  return skills ? [...skills.technical, ...skills.soft] : [];
}

export default function ResumeListPage() {
  const { user } = useAuth();
  const isHR = user.role === 'hr';
  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');
  const [deletingId, setDeletingId] = useState(null);

  const handleDelete = async (resume) => {
    const label = resume.original_filename;
    if (!window.confirm(`Delete "${label}"? This cannot be undone.`)) return;
    setDeletingId(resume.id);
    setError('');
    try {
      await deleteResume(resume.id);
      setResumes((current) => current.filter((item) => item.id !== resume.id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not delete this resume.');
    } finally {
      setDeletingId(null);
    }
  };

  useEffect(() => {
    let active = true;
    listResumes()
      .then((items) => active && setResumes(items))
      .catch((err) => active && setError(err instanceof ApiError ? err.message : 'Could not load resumes.'))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, []);

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return resumes;
    return resumes.filter((resume) => {
      const contact = resume.parsed?.contact || {};
      const haystack = [resume.original_filename, contact.name, contact.email, ...allSkills(resume)]
        .filter(Boolean)
        .join(' ')
        .toLowerCase();
      return haystack.includes(q);
    });
  }, [resumes, query]);

  return (
    <section className="resume-page">
      <header className="resume-page__header">
        <div>
          <h1>{isHR ? 'Candidate resumes' : 'My resume'}</h1>
          <p className="resume-page__sub">{resumes.length} uploaded</p>
        </div>
        <Link to="/resumes/upload" className="btn btn--primary btn--sm">Upload resume</Link>
      </header>

      {resumes.length > 0 && (
        <input
          className="input"
          type="search"
          placeholder="Search by name, email, or skill"
          aria-label="Search resumes"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      )}

      {loading && <p className="page-loading">Loading…</p>}
      {error && <div role="alert" className="auth__alert">{error}</div>}

      {!loading && resumes.length === 0 && (
        <div className="resume-card">
          <p>No resumes yet.</p>
          <Link to="/resumes/upload" className="btn btn--primary btn--sm">Upload one now</Link>
        </div>
      )}

      {visible.length > 0 && (
        <ul className="resume-list">
          {visible.map((resume) => (
            <li key={resume.id} className="resume-card resume-card--row">
              <div>
                <Link to={`/resumes/${resume.id}`} className="resume-list__name">
                  {resume.parsed?.contact?.name || resume.original_filename}
                </Link>
                <p className="resume-list__meta">
                  {resume.original_filename} · {resume.file_type.toUpperCase()} · {new Date(resume.uploaded_at).toLocaleDateString()}
                </p>
                {resume.parse_status === 'failed' && (
                  <p className="form-error">Could not read this file: {resume.parse_error}</p>
                )}
              </div>
              <div className="resume-card__side">
                {resume.parse_status === 'ready' && (
                  <span className="resume-list__count">{allSkills(resume).length} skills found</span>
                )}
                <button type="button" className="btn btn--outline btn--sm" onClick={() => handleDelete(resume)}
                  disabled={deletingId === resume.id}>
                  {deletingId === resume.id ? 'Deleting…' : 'Delete'}
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
      {!loading && resumes.length > 0 && visible.length === 0 && <p>No resumes match “{query}”.</p>}
    </section>
  );
}

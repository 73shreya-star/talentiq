import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth.js';
import { ApiError } from '../../services/api.js';
import { downloadReport, listHistory } from '../../services/historyService.js';

export default function HistoryPage() {
  const { user } = useAuth();
  const [runs, setRuns] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    listHistory()
      .then((items) => active && setRuns(items))
      .catch((err) => active && setError(err instanceof ApiError ? err.message : 'Could not load history.'))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, []);

  const download = async (id) => {
    setError('');
    try {
      await downloadReport(id);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <section className="resume-page">
      <header className="resume-page__header">
        <div>
          <h1>Analysis history</h1>
          <p className="resume-page__sub">
            {user.role === 'hr' ? 'Every screening you have run, newest first.' : 'Your past analyses, newest first.'}
          </p>
        </div>
        <Link to={user.role === 'hr' ? '/hr/dashboard' : '/candidate/dashboard'} className="btn btn--outline btn--sm">
          Dashboard
        </Link>
      </header>

      {loading && <p className="page-loading">Loading…</p>}
      {error && <div role="alert" className="auth__alert">{error}</div>}

      {!loading && runs.length === 0 && (
        <div className="resume-card"><p>No screenings yet.</p></div>
      )}

      {runs.length > 0 && (
        <ul className="resume-list">
          {runs.map((run) => (
            <li key={run.id} className="resume-card resume-card--row">
              <div>
                <p className="resume-list__name">{run.candidate_name || 'Unnamed candidate'}</p>
                <p className="resume-list__meta">
                  {run.job_title || 'Untitled job'} · {new Date(run.created_at).toLocaleString()}
                </p>
              </div>
              <div className="resume-card__side">
                <span className="score-badge">{run.overall_score}</span>
                <Link to={`/history/${run.id}`} className="btn btn--primary btn--sm">View</Link>
                <button type="button" className="btn btn--outline btn--sm" onClick={() => download(run.id)}>
                  Download PDF
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

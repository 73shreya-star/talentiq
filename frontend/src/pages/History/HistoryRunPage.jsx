import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ApiError } from '../../services/api.js';
import { getRun } from '../../services/historyService.js';
import { ResultCard } from '../Jobs/JobScreenPage.jsx';

export default function HistoryRunPage() {
  const { runId } = useParams();
  const [run, setRun] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    getRun(runId)
      .then((item) => active && setRun(item))
      .catch((err) => active && setError(err instanceof ApiError ? err.message : 'Could not open this analysis.'));
    return () => { active = false; };
  }, [runId]);

  if (error) {
    return (
      <section className="resume-page">
        <div role="alert" className="auth__alert">{error}</div>
        <Link to="/history">Back to analysis history</Link>
      </section>
    );
  }
  if (!run) return <p className="page-loading">Loading…</p>;

  return (
    <section className="resume-page">
      <header className="resume-page__header">
        <div>
          <Link to="/history" className="muted">← Analysis history</Link>
          <h1>{run.job_title || 'Untitled job'}{run.job_company ? ` · ${run.job_company}` : ''}</h1>
          <p className="resume-page__sub">
            Screened {new Date(run.created_at).toLocaleString()}
          </p>
        </div>
      </header>

      {/* The saved snapshot is shown exactly as it was when the screening ran. */}
      <ResultCard result={{ ...run, run_id: run.id }} />
    </section>
  );
}

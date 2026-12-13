import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ApiError } from '../../services/api.js';
import { getJob, getJobResults, setCandidateStatus } from '../../services/jobService.js';
import { ComparisonTable, ResultCard } from './JobScreenPage.jsx';

export default function JobResultsPage() {
  const { jobId } = useParams();
  const [job, setJob] = useState(null);
  const [results, setResults] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [statusError, setStatusError] = useState('');

  useEffect(() => {
    let active = true;
    Promise.all([getJob(jobId), getJobResults(jobId)])
      .then(([jobItem, data]) => {
        if (!active) return;
        setJob(jobItem);
        setResults(data.results);
      })
      .catch((err) => active && setError(err instanceof ApiError ? err.message : 'Could not open this job.'))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, [jobId]);

  const updateStatus = async (resumeId, status) => {
    setStatusError('');
    try {
      await setCandidateStatus(jobId, resumeId, status);
      setResults((current) =>
        current.map((r) => (r.resume_id === resumeId ? { ...r, shortlist_status: status } : r))
      );
    } catch (err) {
      setStatusError(err instanceof ApiError ? err.message : 'Could not update the status.');
    }
  };

  if (loading) return <p className="page-loading">Loading…</p>;
  if (error) {
    return (
      <section className="resume-page">
        <div role="alert" className="auth__alert">{error}</div>
        <Link to="/hr/dashboard">Back to dashboard</Link>
      </section>
    );
  }

  return (
    <section className="resume-page">
      <header className="resume-page__header">
        <div>
          <Link to="/hr/dashboard" className="muted">← Dashboard</Link>
          <h1>{job.title}{job.company ? ` · ${job.company}` : ''}</h1>
          <p className="resume-page__sub">
            {results.length} candidate{results.length === 1 ? '' : 's'} screened for this job
          </p>
        </div>
        <Link to={`/jobs/${job.id}`} className="btn btn--outline btn--sm">Screen more resumes</Link>
      </header>

      {results.length === 0 && (
        <div className="resume-card">
          <p>No resumes have been screened against this job yet.</p>
          <Link to={`/jobs/${job.id}`} className="btn btn--primary btn--sm">Choose resumes to screen</Link>
        </div>
      )}

      {results.length > 1 && (
        <div className="resume-card">
          <h2>Side-by-side comparison</h2>
          <ComparisonTable results={results} />
        </div>
      )}

      {statusError && <div role="alert" className="auth__alert">{statusError}</div>}

      {results.map((result) => (
        <ResultCard key={result.resume_id} result={result} onStatusChange={updateStatus} />
      ))}
    </section>
  );
}

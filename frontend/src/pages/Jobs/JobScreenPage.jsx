import { useEffect, useRef, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { ApiError } from '../../services/api.js';
import { useAuth } from '../../hooks/useAuth.js';
import { dashboardPathFor } from '../../utils/routes.js';
import { getJob, screenResumes, setCandidateStatus } from '../../services/jobService.js';
import { downloadReport } from '../../services/historyService.js';
import { listResumes } from '../../services/resumeService.js';

function Chips({ items, tone, empty }) {
  if (!items.length) return <span className="muted">{empty}</span>;
  return (
    <span className="chip-list">
      {items.map((item) => <span key={item} className={`chip chip--${tone}`}>{item}</span>)}
    </span>
  );
}

export function ComparisonTable({ results }) {
  const rows = results[0].components.map((component) => component.key);
  return (
    <div className="table-wrap">
      <table className="rank-table">
        <thead>
          <tr>
            <th scope="col">Part of the score</th>
            {results.map((result) => (
              <th key={result.resume_id} scope="col" className="num">{result.candidate_name}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((key) => (
            <tr key={key}>
              <td>{results[0].components.find((c) => c.key === key).label}</td>
              {results.map((result) => {
                const c = result.components.find((x) => x.key === key);
                return (
                  <td key={result.resume_id} className="num">
                    {c.score === null ? 'not scored' : `${c.score} (${c.weight_percent}%)`}
                  </td>
                );
              })}
            </tr>
          ))}
          <tr>
            <td><strong>Overall</strong></td>
            {results.map((result) => (
              <td key={result.resume_id} className="num"><strong>{result.overall_score}</strong></td>
            ))}
          </tr>
        </tbody>
      </table>
    </div>
  );
}

const STATUS_OPTIONS = [
  { value: 'shortlisted', label: 'Shortlist' },
  { value: 'in_review', label: 'In review' },
  { value: 'not_selected', label: 'Not selected' },
];

export function ResultCard({ result, onStatusChange }) {
  return (
    <article className="resume-card">
      <div className="result-head">
        {result.rank != null && <span className="rank">#{result.rank}</span>}
        <div className="result-head__text">
          <h2>{result.candidate_name || 'Unnamed candidate'}</h2>
          <p className="muted">Overall {result.overall_score}/100</p>
        </div>
        <span className="score-badge">{result.overall_score}</span>
      </div>

      {onStatusChange && (
        <div className="status-row">
          <span className="muted">Shortlist:</span>
          {STATUS_OPTIONS.map((option) => {
            const active = result.shortlist_status === option.value;
            return (
              <button
                key={option.value}
                type="button"
                className={`btn btn--sm ${active ? 'btn--navy' : 'btn--outline'}`}
                onClick={() => onStatusChange(result.resume_id, active ? null : option.value)}
              >
                {option.label}
              </button>
            );
          })}
        </div>
      )}

      <div className="score-row">
        <span>Skills: {result.skill_score ?? 'not scored (no skills in job)'}</span>
        <span>Keywords: {result.keyword_score}</span>
        <span>ATS: {result.ats_score}</span>
      </div>

      <p><strong>Matching skills:</strong> <Chips items={result.matched_skills} tone="success" empty="none" /></p>
      <p><strong>Missing skills:</strong> <Chips items={result.missing_skills} tone="danger" empty="none" /></p>

      <details>
        <summary>How this score was calculated</summary>
        <p className="muted">Formula: {result.how_scored.formula}</p>
        <p className="muted">{result.how_scored.rule}</p>
        <p className="muted">Keywords shared with the job: {result.matched_keyword_count} of {result.job_keyword_count}</p>
      </details>

      <details>
        <summary>Score breakdown</summary>
        <ul className="detail-list">
          {result.components.map((c) => (
            <li key={c.key}>
              <strong>{c.label}:</strong> {c.score === null ? 'not scored' : `${c.score} × ${c.weight_percent}% = ${c.contribution}`}
              <span className="muted"> — {c.reason}</span>
            </li>
          ))}
        </ul>
      </details>

      {result.ranking_reason && <p className="muted">Ranking: {result.ranking_reason}</p>}

      {result.run_id && (
        <button type="button" className="btn btn--outline btn--sm" onClick={() => downloadReport(result.run_id)}>
          Download PDF report
        </button>
      )}

      {result.semantic_similarity && (
        <p className="muted">
          Text similarity (separate from the score):{' '}
          {result.semantic_similarity.available
            ? `${result.semantic_similarity.score} (${result.semantic_similarity.model})`
            : result.semantic_similarity.reason}
        </p>
      )}

      {result.suggestions && result.suggestions.length > 0 && (
        <details>
          <summary>Suggestions ({result.suggestions.length})</summary>
          <ul className="detail-list">
            {result.suggestions.map((item) => (
              <li key={item.text}>
                <span className={`chip chip--${item.priority === 'high' ? 'danger' : 'neutral'}`}>{item.priority}</span>{' '}
                {item.text}
              </li>
            ))}
          </ul>
        </details>
      )}

      <details>
        <summary>ATS checks ({result.ats.checks.filter((c) => c.passed).length}/{result.ats.checks.length} passed)</summary>
        <ul className="detail-list">
          {result.ats.checks.map((check) => (
            <li key={check.label}>
              {check.passed ? '✓' : '✗'} {check.label}
              {!check.passed && <span className="muted"> — {check.advice}</span>}
            </li>
          ))}
        </ul>
        <p className="muted">{result.ats.limitation}</p>
      </details>

      <p className="muted">Not run yet: {result.not_run.join('; ')}.</p>
      <p className="muted">{result.decision_note}</p>
      <Link to={`/resumes/${result.resume_id}`}>Open resume</Link>
    </article>
  );
}

export default function JobScreenPage() {
  const { jobId } = useParams();
  const { user } = useAuth();
  const [job, setJob] = useState(null);
  const [resumes, setResumes] = useState([]);
  const [selected, setSelected] = useState([]);
  const [outcome, setOutcome] = useState(null);
  const [error, setError] = useState('');
  const [running, setRunning] = useState(false);
  const autoRan = useRef(false);

  useEffect(() => {
    let active = true;
    Promise.all([getJob(jobId), listResumes()])
      .then(([jobItem, resumeItems]) => {
        if (!active) return;
        setJob(jobItem);
        setResumes(resumeItems.filter((r) => r.parse_status === 'ready'));
      })
      .catch((err) => active && setError(err instanceof ApiError ? err.message : 'Could not load this job.'));
    return () => { active = false; };
  }, [jobId]);

  const toggleAll = () => {
    setSelected(selected.length === resumes.length ? [] : resumes.map((resume) => resume.id));
  };

  const toggle = (id) => {
    setSelected((current) => (current.includes(id) ? current.filter((x) => x !== id) : [...current, id]));
  };

  const runScreen = async (ids) => {
    setError('');
    setRunning(true);
    try {
      setOutcome(await screenResumes(jobId, ids));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Screening failed. Try again.');
    } finally {
      setRunning(false);
    }
  };

  // Candidates get their own resume analysed straight away, with no list to choose from.
  useEffect(() => {
    if (user.role === 'candidate' && job && resumes.length > 0 && !autoRan.current) {
      autoRan.current = true;
      runScreen([resumes[0].id]);
    }
  }, [job, resumes]);

  const handleScreen = () => runScreen(selected);

  const updateStatus = async (resumeId, status) => {
    setError('');
    try {
      await setCandidateStatus(jobId, resumeId, status);
      setOutcome((current) => ({
        ...current,
        results: current.results.map((r) => (r.resume_id === resumeId ? { ...r, shortlist_status: status } : r)),
      }));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not update the status.');
    }
  };

  if (error && !job) return <section className="resume-page"><div role="alert" className="auth__alert">{error}</div></section>;
  if (!job) return <p className="page-loading">Loading…</p>;

  return (
    <section className="resume-page">
      <header className="resume-page__header">
        <div>
          <Link to={dashboardPathFor(user.role)} className="muted">← Dashboard</Link>
          <h1>{job.title}{job.company ? ` · ${job.company}` : ''}</h1>
          <p className="resume-page__sub">
            Skills this job asks for: <Chips items={job.required_skills} tone="neutral" empty="none found in the text" />
          </p>
        </div>
      </header>

      {error && <div role="alert" className="auth__alert">{error}</div>}

      {!outcome && user.role === 'candidate' && (
        <div className="resume-card">
          {resumes.length === 0 ? (
            <p>You need a resume first. <Link to="/resumes/upload">Upload one</Link>.</p>
          ) : (
            <p>{running ? 'Analysing your resume…' : 'Preparing your analysis…'}</p>
          )}
          {error && <div role="alert" className="auth__alert">{error}</div>}
        </div>
      )}

      {!outcome && user.role !== 'candidate' && (
        <div className="resume-card">
          <h2>Choose resumes to compare</h2>
          {resumes.length === 0 && (
            <p>No readable resumes yet. <Link to="/resumes/upload">Upload one first</Link>.</p>
          )}
          {resumes.length > 0 && (
            <button type="button" className="btn btn--outline btn--sm" onClick={toggleAll}>
              {selected.length === resumes.length ? 'Clear selection' : 'Select all'}
            </button>
          )}
          {resumes.map((resume) => (
            <label key={resume.id} className="check-row">
              <input type="checkbox" checked={selected.includes(resume.id)} onChange={() => toggle(resume.id)} />
              {resume.parsed?.contact?.name || resume.original_filename}
            </label>
          ))}
          <button type="button" className="btn btn--primary" onClick={handleScreen}
            disabled={running || selected.length === 0}>
            {running ? 'Screening…' : `Screen ${selected.length || ''} selected`}
          </button>
        </div>
      )}

      {outcome && (
        <>
          <h2 className="results-title">{user.role === 'hr' ? 'Ranked results' : 'Your analysis'}</h2>
          {outcome.results.length === 0 && <p>No resumes could be scored.</p>}
          {user.role === 'hr' && outcome.results.length > 1 && (
            <div className="resume-card">
              <h2>Side-by-side comparison</h2>
              <ComparisonTable results={outcome.results} />
            </div>
          )}
          {outcome.results.map((result) => (
            <ResultCard key={result.resume_id} result={result} onStatusChange={updateStatus} />
          ))}
          {outcome.not_screened.length > 0 && (
            <div className="resume-card">
              <h2>Not scored</h2>
              <ul className="detail-list">
                {outcome.not_screened.map((item) => <li key={item.resume_id}>{item.message}</li>)}
              </ul>
            </div>
          )}
          {user.role !== 'candidate' && (
            <button type="button" className="btn btn--outline btn--sm" onClick={() => setOutcome(null)}>
              Screen different resumes
            </button>
          )}
        </>
      )}
    </section>
  );
}

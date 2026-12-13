import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth.js';
import { listJobs } from '../../services/jobService.js';

/** Temporary dashboard that proves login works. Screening tools are added in later build phases. */
export default function DashboardPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const isHR = user.role === 'hr';
  const [recentJobs, setRecentJobs] = useState([]);

  useEffect(() => {
    if (!isHR) return;
    let active = true;
    listJobs()
      .then((jobs) => active && setRecentJobs(jobs.slice(0, 5)))
      .catch(() => {});
    return () => { active = false; };
  }, [isHR]);

  const handleLogout = () => {
    // Leave the protected page first, so the guard doesn't redirect to /login mid-logout.
    navigate('/', { replace: true });
    logout();
  };

  return (
    <section className="dashboard">
      <header className="dashboard__header">
        <div>
          <p className="auth__eyebrow">{isHR ? 'Recruiter portal' : 'Candidate portal'}</p>
          <h1>Welcome, {user.full_name}</h1>
        </div>
        <button type="button" className="btn btn--outline btn--sm" onClick={handleLogout}>
          Log out
        </button>
      </header>

      <div className="dashboard__card">
        <p>
          You are signed in as <strong>{user.email}</strong>
          {isHR && user.company_name ? ` at ${user.company_name}` : ''}.
        </p>
        <div className="dashboard__actions">
          <Link to="/resumes/upload" className="btn btn--primary btn--sm">
            {isHR ? 'Upload candidate resumes' : 'Upload my resume'}
          </Link>
          {isHR && (
            <Link to="/jobs/new" className="btn btn--primary btn--sm">Add a job description</Link>
          )}
          {!isHR && (
            <Link to="/jobs/new" className="btn btn--primary btn--sm">Check my resume against a job</Link>
          )}
          <Link to="/history" className="btn btn--outline btn--sm">Analysis history</Link>
          <Link to="/resumes" className="btn btn--outline btn--sm">
            {isHR ? 'View candidate resumes' : 'View my resume'}
          </Link>
        </div>
      </div>

      {isHR && (
        <div className="dashboard__card">
          <h2>Recent jobs</h2>
          {recentJobs.length === 0 && <p className="dashboard__note">No jobs yet. Add a job description to begin.</p>}
          {recentJobs.length > 0 && (
            <ul className="resume-list">
              {recentJobs.map((job) => (
                <li key={job.id} className="resume-card resume-card--row">
                  <div>
                    <p className="resume-list__name">{job.title}{job.company ? ` · ${job.company}` : ''}</p>
                    <p className="resume-list__meta">Created {new Date(job.created_at).toLocaleString()}</p>
                  </div>
                  <Link to={`/jobs/${job.id}/results`} className="btn btn--outline btn--sm">Open results</Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}

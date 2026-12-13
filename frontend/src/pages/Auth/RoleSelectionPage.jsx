import { Link } from 'react-router-dom';
import { Briefcase, UserRound } from 'lucide-react';

export default function RoleSelectionPage() {
  return (
    <section className="auth">
      <div className="auth__card auth__card--wide">
        <h1>Who are you signing up as?</h1>
        <p className="auth__sub">You can only pick one. You'll use your own portal after you sign up.</p>

        <div className="role-grid">
          <Link to="/register?role=hr" className="role-card">
            <span className="role-card__icon" aria-hidden="true"><Briefcase size={22} /></span>
            <h2>Recruiter / HR</h2>
            <p>Screen many resumes against one job description and compare candidates.</p>
          </Link>
          <Link to="/register?role=candidate" className="role-card">
            <span className="role-card__icon" aria-hidden="true"><UserRound size={22} /></span>
            <h2>Job seeker</h2>
            <p>Check how well your resume matches a role and get improvement tips.</p>
          </Link>
        </div>

        <p className="auth__switch">Already have an account? <Link to="/login">Log in</Link></p>
      </div>
    </section>
  );
}

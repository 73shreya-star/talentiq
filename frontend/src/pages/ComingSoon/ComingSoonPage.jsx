import { Link } from 'react-router-dom';
import { ArrowLeft, Construction } from 'lucide-react';

/** Placeholder for pages that are scheduled for upcoming build increments. */
export default function ComingSoonPage({ title, step }) {
  return (
    <section className="placeholder">
      <div className="placeholder__card">
        <span className="placeholder__icon" aria-hidden="true">
          <Construction size={22} />
        </span>
        <p className="placeholder__step">Build step {step} of 13</p>
        <h1>{title}</h1>
        <p>This page is scheduled for the next build increment and will follow the same design system.</p>
        <Link to="/" className="placeholder__back">
          <ArrowLeft size={16} aria-hidden="true" /> Back to landing page
        </Link>
      </div>
    </section>
  );
}

import { Link } from 'react-router-dom';
import Logo from '../common/Logo.jsx';
import { navLinks } from '../../data/landingContent.js';

export default function Footer() {
  return (
    <footer className="footer" id="about">
      <div className="container footer__inner">
        <div className="footer__brand">
          <Logo light />
          <p className="footer__tagline">
            Explainable resume screening built for modern recruiting teams and job seekers.
          </p>
        </div>
        <nav className="footer__links" aria-label="Footer">
          {navLinks.map((link) =>
            link.to ? (
              <Link key={link.label} to={link.to}>
                {link.label}
              </Link>
            ) : (
              <a key={link.label} href={link.href}>
                {link.label}
              </a>
            )
          )}
        </nav>
      </div>
    </footer>
  );
}

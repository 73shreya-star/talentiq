import { useState } from 'react';
import { Link } from 'react-router-dom';
import { Menu, X } from 'lucide-react';
import Logo from '../common/Logo.jsx';
import Button from '../common/Button.jsx';
import { navLinks } from '../../data/landingContent.js';

export default function Navbar() {
  const [open, setOpen] = useState(false);

  return (
    <header className={`navbar ${open ? 'navbar--open' : ''}`}>
      <div className="navbar__inner">
        <Link to="/" className="navbar__brand" aria-label="TalentIQ home">
          <Logo />
        </Link>

        <nav className="navbar__links" aria-label="Primary">
          {navLinks.map((link) =>
            link.to ? (
              <Link key={link.label} to={link.to} className="navbar__link" onClick={() => setOpen(false)}>
                {link.label}
              </Link>
            ) : (
              <a key={link.label} href={link.href} className="navbar__link" onClick={() => setOpen(false)}>
                {link.label}
              </a>
            )
          )}
        </nav>

        <div className="navbar__actions">
          <Button to="/login" variant="ghost" className="navbar__login">
            Login
          </Button>
          <Button to="/role" variant="primary" size="sm">
            Get Started
          </Button>
          <button
            type="button"
            className="navbar__toggle"
            aria-expanded={open}
            aria-label={open ? 'Close menu' : 'Open menu'}
            onClick={() => setOpen((v) => !v)}
          >
            {open ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>
    </header>
  );
}

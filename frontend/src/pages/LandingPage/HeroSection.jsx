import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import HeroPreview from './previews/HeroPreview.jsx';
import { heroContent } from '../../data/landingContent.js';

export default function HeroSection() {
  return (
    <section className="hero" id="home" aria-labelledby="hero-title">
      <div className="container hero__grid">
        <div className="hero__copy">
          <Badge variant="blue" uppercase dot>
            {heroContent.badge}
          </Badge>

          <h1 id="hero-title" className="hero__title">
            {heroContent.titleLines.map((line) => (
              <span key={line} className="hero__title-line">
                {line}
              </span>
            ))}
          </h1>

          <p className="hero__lead">{heroContent.description}</p>

          <div className="cta-row">
            <Button to="/role">
              Get Started
            </Button>
            <Button href="#recruiters" variant="outline">
              Explore Portals
            </Button>
          </div>

          <p className="hero__footnote">{heroContent.footnote}</p>
        </div>

        <div className="hero__preview">
          <HeroPreview />
        </div>
      </div>
    </section>
  );
}

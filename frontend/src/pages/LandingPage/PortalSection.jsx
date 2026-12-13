import { ArrowRight } from 'lucide-react';
import Badge from '../../components/common/Badge.jsx';
import Button from '../../components/common/Button.jsx';
import FeatureCard from '../../components/common/FeatureCard.jsx';

/**
 * Reusable split section: copy + feature grid + CTA on one side,
 * product preview on the other. `reverse` swaps the sides.
 */
export default function PortalSection({ config, preview, reverse = false, tone = 'muted' }) {
  const { id, eyebrow, titleLines, description, features, ctaLabel, ctaTo, ctaNote } = config;

  return (
    <section
      id={id}
      className={`portal portal--${tone} ${reverse ? 'portal--reverse' : ''}`}
      aria-labelledby={`${id}-title`}
    >
      <div className="container portal__grid">
        <div className="portal__copy">
          <Badge variant="blue" uppercase>
            {eyebrow}
          </Badge>

          <h2 id={`${id}-title`} className="section-title">
            {titleLines.map((line) => (
              <span key={line} className="section-title__line">
                {line}
              </span>
            ))}
          </h2>

          <p className="portal__lead">{description}</p>

          <div className="portal__cards">
            {features.map((feature) => (
              <FeatureCard
                key={feature.title}
                icon={feature.icon}
                title={feature.title}
                description={feature.description}
                muted={tone === 'white'}
              />
            ))}
          </div>

          <div className="portal__cta">
            <Button to={ctaTo} variant="navy" icon={ArrowRight}>
              {ctaLabel}
            </Button>
            <p className="portal__note">{ctaNote}</p>
          </div>
        </div>

        <div className="portal__preview">{preview}</div>
      </div>
    </section>
  );
}

/** Icon + title + description card used across marketing sections. */
export default function FeatureCard({ icon: Icon, title, description, muted = false }) {
  return (
    <article className={`feature-card ${muted ? 'feature-card--muted' : ''}`}>
      <div className="feature-card__icon" aria-hidden="true">
        <Icon size={20} />
      </div>
      <h3 className="feature-card__title">{title}</h3>
      <p className="feature-card__text">{description}</p>
    </article>
  );
}

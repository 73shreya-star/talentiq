import { workflowSection } from '../../data/landingContent.js';

export default function HowItWorksSection() {
  const { id, title, description, steps } = workflowSection;

  return (
    <section id={id} className="workflow" aria-labelledby="how-title">
      <div className="container">
        <div className="workflow__head">
          <h2 id="how-title" className="section-title">{title}</h2>
          <p className="workflow__lead">{description}</p>
        </div>

        <div className="workflow__cards">
          {steps.map((step) => {
            const Icon = step.icon;
            return (
              <article key={step.title} className="step-card">
                <div className="feature-card__icon" aria-hidden="true">
                  <Icon size={20} />
                </div>
                <h3 className="step-card__title">{step.title}</h3>
                <p className="step-card__text">{step.description}</p>
              </article>
            );
          })}
        </div>
      </div>
    </section>
  );
}

import { FileText, LayoutDashboard, Sparkles } from 'lucide-react';
import Badge from '../../../components/common/Badge.jsx';
import { heroPreviewCandidates, MOCK_DATA_NOTICE } from '../../../data/mockData.js';

/** Product preview shown beside the hero copy. Uses mock data only. */
export default function HeroPreview() {
  return (
    <div className="preview-card" aria-label="Screening workspace preview">
      <header className="preview-card__header">
        <div className="preview-card__title-group">
          <span className="icon-tile icon-tile--navy" aria-hidden="true">
            <LayoutDashboard size={20} />
          </span>
          <div>
            <h3 className="preview-card__title">Screening Workspace</h3>
            <p className="preview-card__sub">Role: Senior Product Designer</p>
          </div>
        </div>
        <Badge variant="blue" compact icon={Sparkles}>
          Analysis Ready
        </Badge>
      </header>

      <div className="upload-strip">
        <div className="upload-strip__info">
          <span className="icon-tile icon-tile--outlined" aria-hidden="true">
            <FileText size={18} />
          </span>
          <div>
            <p className="upload-strip__title">18 Resumes Uploaded</p>
            <p className="upload-strip__sub">Matched against JD_Product_Designer.pdf</p>
          </div>
        </div>
        <Badge variant="success" compact>
          100% Screened
        </Badge>
      </div>

      <section className="ranking">
        <div className="ranking__head">
          <span className="eyebrow">Top ranked candidates</span>
          <span className="eyebrow eyebrow--link">Compatibility</span>
        </div>

        {heroPreviewCandidates.map((candidate) => (
          <article
            key={candidate.id}
            className={`candidate-row ${candidate.highlighted ? 'candidate-row--highlight' : ''}`}
          >
            <div className="candidate-row__main">
              <span className={`avatar ${candidate.highlighted ? 'avatar--navy' : ''}`} aria-hidden="true">
                {candidate.initials}
              </span>
              <div className="candidate-row__text">
                <div className="candidate-row__name-line">
                  <span className="candidate-row__name">{candidate.name}</span>
                  {candidate.rankLabel && <Badge variant="blue" compact>{candidate.rankLabel}</Badge>}
                </div>
                <p className="candidate-row__meta">{candidate.meta}</p>
              </div>
            </div>
            <span className={`score-pill ${candidate.score >= 90 ? 'score-pill--top' : ''}`}>{candidate.score}%</span>

            {candidate.skills && (
              <div className="candidate-row__skills">
                {candidate.skills.map((skill) => (
                  <span key={skill} className="chip chip--neutral">{skill}</span>
                ))}
              </div>
            )}
          </article>
        ))}
      </section>

      <p className="preview-notice">{MOCK_DATA_NOTICE}</p>
    </div>
  );
}

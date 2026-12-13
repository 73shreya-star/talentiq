import { AlertCircle, Check, FileText, Briefcase, Lightbulb } from 'lucide-react';
import Badge from '../../../components/common/Badge.jsx';
import ScoreRing from '../../../components/common/ScoreRing.jsx';
import { candidatePreview, MOCK_DATA_NOTICE } from '../../../data/mockData.js';

/** Candidate analysis preview. Uses mock data only. */
export default function CandidatePreview() {
  const { resumeName, targetRole, score, summary, matchingSkills, missingSkills, suggestions } = candidatePreview;

  return (
    <div className="preview-card preview-card--flat" aria-label="Candidate analysis preview">
      <div className="input-pair">
        <div className="input-pair__item">
          <span className="eyebrow eyebrow--inline">
            <FileText size={18} aria-hidden="true" /> Your resume
          </span>
          <p className="input-pair__value">{resumeName}</p>
        </div>
        <div className="input-pair__item">
          <span className="eyebrow eyebrow--inline">
            <Briefcase size={18} aria-hidden="true" /> Target role
          </span>
          <p className="input-pair__value">{targetRole}</p>
        </div>
      </div>

      <div className="score-summary">
        <ScoreRing value={score} size={112} stroke={10} label="Match" />
        <div className="score-summary__text">
          <Badge variant="blue" compact>Strong Alignment</Badge>
          <h3 className="score-summary__title">Compatibility Score</h3>
          <p className="score-summary__desc">{summary}</p>
        </div>
      </div>

      <div className="skills-split">
        <div className="skills-box">
          <span className="eyebrow eyebrow--success">
            <Check size={16} aria-hidden="true" /> Matching skills
          </span>
          <div className="skills-box__list">
            {matchingSkills.map((skill) => (
              <span key={skill} className="chip chip--success">{skill}</span>
            ))}
          </div>
        </div>
        <div className="skills-box">
          <span className="eyebrow eyebrow--danger">
            <AlertCircle size={16} aria-hidden="true" /> Missing skills
          </span>
          <div className="skills-box__list">
            {missingSkills.map((skill) => (
              <span key={skill} className="chip chip--danger">{skill}</span>
            ))}
          </div>
        </div>
      </div>

      <div className="suggestions">
        <span className="eyebrow eyebrow--inline">
          <Lightbulb size={16} aria-hidden="true" /> Improvement suggestions
        </span>
        <ul className="suggestions__list">
          {suggestions.map((text) => (
            <li key={text}>{text}</li>
          ))}
        </ul>
      </div>

      <p className="preview-notice">{MOCK_DATA_NOTICE}</p>
    </div>
  );
}

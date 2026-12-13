import { FileText } from 'lucide-react';
import Badge from '../../../components/common/Badge.jsx';
import { recruiterPreview, MOCK_DATA_NOTICE } from '../../../data/mockData.js';

/** Recruiter batch-screening preview. Uses mock data only. */
export default function RecruiterPreview() {
  const { jobTitle, jobSummary, files, totalFiles, rows } = recruiterPreview;

  return (
    <div className="preview-card preview-card--flat" aria-label="Recruiter dashboard preview">
      <header className="preview-card__header preview-card__header--divider">
        <div>
          <p className="eyebrow eyebrow--blue">Recruiter portal</p>
          <h3 className="preview-card__title preview-card__title--lg">Batch Resume Screening</h3>
        </div>
        <Badge variant="success" compact>
          24 Screened
        </Badge>
      </header>

      <div className="field-block">
        <span className="eyebrow">Job description</span>
        <div className="field-box">
          <p className="field-box__title">{jobTitle}</p>
          <p className="field-box__text">{jobSummary}</p>
        </div>
      </div>

      <div className="field-block">
        <div className="ranking__head">
          <span className="eyebrow">Uploaded resumes ({totalFiles} files)</span>
          <span className="eyebrow eyebrow--blue">Batch #104</span>
        </div>
        <div className="file-chips">
          {files.map((file) => (
            <span key={file} className="file-chip">
              <FileText size={15} aria-hidden="true" />
              {file}
            </span>
          ))}
          <span className="chip chip--blue">+{totalFiles - files.length} more</span>
        </div>
      </div>

      <div className="table-wrap">
        <table className="rank-table">
          <thead>
            <tr>
              <th scope="col">Candidate</th>
              <th scope="col" className="num">Match</th>
              <th scope="col" className="status-col">Status</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <td>
                  <span className="rank-table__name">{row.name}</span>
                  <span className="rank-table__skills">{row.skills}</span>
                </td>
                <td className={`num score score--${row.tone === 'blue' ? 'blue' : row.tone === 'success' ? 'success' : 'neutral'}`}>
                  {row.match}%
                </td>
                <td className="status-col">
                  <Badge variant={row.tone} compact>
                    {row.status}
                  </Badge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="preview-notice">{MOCK_DATA_NOTICE}</p>
    </div>
  );
}

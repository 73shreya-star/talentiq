import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { FileText, Upload } from 'lucide-react';
import { useAuth } from '../../hooks/useAuth.js';
import { ApiError } from '../../services/api.js';
import { uploadResumes } from '../../services/resumeService.js';

const ACCEPTED = '.pdf,.docx';
const MAX_BYTES = 10 * 1024 * 1024;

export default function ResumeUploadPage() {
  const { user } = useAuth();
  const isHR = user.role === 'hr';
  const inputRef = useRef(null);
  const [selected, setSelected] = useState([]);
  const [clientError, setClientError] = useState('');
  const [results, setResults] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [serverError, setServerError] = useState('');
  const [dragging, setDragging] = useState(false);

  const addFiles = (fileList) => {
    setClientError('');
    setResults(null);
    const incoming = Array.from(fileList);
    const problems = [];
    const valid = incoming.filter((file) => {
      const lower = file.name.toLowerCase();
      if (!lower.endsWith('.pdf') && !lower.endsWith('.docx')) {
        problems.push(`${file.name}: only PDF and DOCX files are accepted.`);
        return false;
      }
      if (file.size > MAX_BYTES) {
        problems.push(`${file.name}: larger than 10 MB.`);
        return false;
      }
      return true;
    });
    if (problems.length) setClientError(problems.join(' '));

    const next = isHR ? [...selected, ...valid] : valid.slice(0, 1);
    if (!isHR && valid.length > 1) setClientError('Job seekers can upload one resume at a time.');
    setSelected(next);
  };

  const handleDrop = (event) => {
    event.preventDefault();
    setDragging(false);
    addFiles(event.dataTransfer.files);
  };

  const handleUpload = async () => {
    setServerError('');
    setUploading(true);
    try {
      const data = await uploadResumes(selected);
      setResults(data.results);
      if (data.created > 0) setSelected([]);
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : 'Upload failed. Check your connection and try again.');
      // Keep the file list tidy when the server refuses the whole upload.
      if (err instanceof ApiError && err.status === 409) setSelected([]);
    } finally {
      setUploading(false);
    }
  };

  return (
    <section className="resume-page">
      <header className="resume-page__header">
        <div>
          <h1>{isHR ? 'Upload candidate resumes' : 'Upload your resume'}</h1>
          <p className="resume-page__sub">
            {isHR
              ? 'Add one or more PDF or DOCX resumes. Each one is read and summarised separately.'
              : 'Add your PDF or DOCX resume. We read it and show what we found.'}
          </p>
        </div>
        <Link to="/resumes" className="btn btn--outline btn--sm">My resumes</Link>
      </header>

      <div
        className={`dropzone ${dragging ? 'dropzone--active' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <Upload size={28} aria-hidden="true" />
        <p><strong>Drag files here</strong> or</p>
        <button type="button" className="btn btn--navy btn--sm" onClick={() => inputRef.current?.click()}>
          Choose {isHR ? 'files' : 'a file'}
        </button>
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPTED}
          multiple={isHR}
          hidden
          onChange={(e) => { addFiles(e.target.files); e.target.value = ''; }}
        />
        <p className="dropzone__hint">PDF or DOCX, up to 10 MB each</p>
      </div>

      {clientError && <div role="alert" className="auth__alert">{clientError}</div>}
      {serverError && (
        <div role="alert" className="auth__alert">
          {serverError}
          {serverError.includes('Delete it') && (
            <>
              {' '}<Link to="/resumes">Go to My resumes to delete it</Link>.
            </>
          )}
        </div>
      )}

      {selected.length > 0 && (
        <div className="resume-card">
          <h2>Ready to upload ({selected.length})</h2>
          <ul className="file-list">
            {selected.map((file, index) => (
              <li key={`${file.name}-${index}`}>
                <FileText size={16} aria-hidden="true" /> {file.name}
                <button
                  type="button"
                  className="link-button"
                  onClick={() => setSelected(selected.filter((_, i) => i !== index))}
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
          <button type="button" className="btn btn--primary" onClick={handleUpload} disabled={uploading}>
            {uploading ? 'Reading resumes…' : 'Upload and analyse'}
          </button>
        </div>
      )}

      {results && (
        <div className="resume-card">
          <h2>Results</h2>
          <ul className="result-list">
            {results.map((result, index) => (
              <li key={`${result.file}-${index}`} className={`result result--${result.status === 'error' ? 'error' : result.resume.parse_status}`}>
                <strong>{result.file}</strong>
                {result.status === 'error' && <span> — {result.message}</span>}
                {result.status === 'created' && result.resume.parse_status === 'ready' && (
                  <span>
                    {' '}— read successfully.{' '}
                    <Link to={`/resumes/${result.resume.id}`}>View details</Link>
                  </span>
                )}
                {result.status === 'created' && result.resume.parse_status === 'failed' && (
                  <span> — saved, but {result.resume.parse_error}</span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

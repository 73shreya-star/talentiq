/**
 * MOCK DATA: for UI development only.
 * These scores and candidates are illustrative and are NOT AI-generated results.
 * Replace with API responses from the Flask backend once it is available.
 */

export const MOCK_DATA_NOTICE = 'Illustrative sample data';

// Landing page hero preview
export const heroPreviewCandidates = [
  {
    id: 'mock-1',
    initials: 'ER',
    name: 'Elena Rostova',
    meta: '7 yrs SaaS Product Design · ex-Linear',
    score: 94,
    rankLabel: '#1 Rank',
    skills: ['Design Systems', 'B2B Workflows', 'Figma Prototyping'],
    highlighted: true,
  },
  { id: 'mock-2', initials: 'MK', name: 'Marcus Kim', meta: '5 yrs UX Architecture · 8/9 skills matched', score: 88 },
  { id: 'mock-3', initials: 'SP', name: 'Sofia Patel', meta: '4 yrs Product UI · 7/9 skills matched', score: 81 },
];

// Recruiter preview
export const recruiterPreview = {
  jobTitle: 'Senior Backend Engineer',
  jobSummary: 'Seeking 5+ years in Go or Python, distributed systems, PostgreSQL, and Kubernetes cloud infrastructure.',
  files: ['marcus_chen_cv.pdf', 'priya_nair_resume.pdf', 'david_okafor_cv.pdf'],
  totalFiles: 24,
  rows: [
    { id: 'r1', name: 'Marcus Chen', skills: 'Go, K8s, PostgreSQL', match: 96, status: 'Shortlisted', tone: 'success' },
    { id: 'r2', name: 'Priya Nair', skills: 'Python, AWS, SQL', match: 91, status: 'Strong Fit', tone: 'blue' },
    { id: 'r3', name: 'David Okafor', skills: 'Go, Docker, Redis', match: 84, status: 'In Review', tone: 'warning' },
    { id: 'r4', name: 'Hannah Brooks', skills: 'Java, Spring, MySQL', match: 72, status: 'Partial Match', tone: 'neutral' },
  ],
};

// Candidate preview
export const candidatePreview = {
  resumeName: 'sarah_jenkins_cv.pdf',
  targetRole: 'Product Manager, Growth',
  score: 82,
  summary: 'Your product strategy and analytics experience aligns closely. Addressing 2 missing skills could raise your match.',
  matchingSkills: ['Product Strategy', 'SQL & Analytics', 'A/B Testing'],
  missingSkills: ['Cohort Retention', 'PLG Funnels'],
  suggestions: [
    'Quantify activation and retention lift in your onboarding redesign bullet points.',
    'Include explicit experience with self-serve PLG funnel metrics mentioned in the role.',
  ],
};

import {
  BarChart3,
  Lightbulb,
  ListChecks,
  Gauge,
  FileSearch,
  Sparkles,
  Target,
  Scale,
  Upload,
  Trophy,
  Layers,
} from 'lucide-react';

/** Static marketing copy taken from the Figma landing page. */

export const navLinks = [
  { label: 'Home', to: '/' },
  { label: 'For Recruiters', href: '#recruiters' },
  { label: 'For Candidates', href: '#candidates' },
  { label: 'How It Works', href: '#how-it-works' },
  { label: 'About', href: '#about' },
];

export const heroContent = {
  badge: 'Explainable resume screening platform',
  titleLines: ['The Right Talent.', 'Without the', 'Endless Searching.'],
  description:
    "Finding the right candidate or the right opportunity shouldn't feel like searching for a needle in a haystack. Let TalentIQ take the effort out of resume screening and help you make more informed career decisions.",
  footnote: 'Built for recruiters looking for talent and candidates looking for their next opportunity.',
};

export const recruiterSection = {
  id: 'recruiters',
  eyebrow: 'For Recruiters',
  titleLines: ['Find the Right', 'Candidates. Faster.'],
  description:
    'Stop going through resumes one by one. Upload multiple candidate resumes, add your job description, and let TalentIQ analyse their compatibility. Discover relevant candidates based on how well their skills, experience, and qualifications align with your requirements.',
  features: [
    { icon: Upload, title: 'Bulk Resume Upload', description: 'Upload multiple resumes and screen them together.' },
    { icon: Sparkles, title: 'Skill-Based Matching', description: 'Compare candidate profiles against your job requirements.' },
    { icon: Trophy, title: 'Smart Candidate Ranking', description: 'Identify candidates with stronger matches based on screening results.' },
    { icon: BarChart3, title: 'Detailed Match Insights', description: 'Understand how each candidate aligns with the job description.' },
  ],
  ctaLabel: 'Continue as HR',
  ctaTo: '/role',
  ctaNote: "Your next great hire could be among the resumes you haven't reviewed yet.",
};

export const candidateSection = {
  id: 'candidates',
  eyebrow: 'For Job Seekers',
  titleLines: ['Know Where Your', 'Resume Stands.'],
  description:
    "Wondering whether your resume matches the job you're applying for? Upload your resume along with the job description and get a transparent analysis of how well your profile aligns with the role. Understand your strengths, identify missing skills, and discover areas where your resume could improve.",
  features: [
    { icon: FileSearch, title: 'Resume Analysis', description: 'Get your resume evaluated against a specific job description.' },
    { icon: Gauge, title: 'Compatibility Score', description: 'Understand how closely your profile matches the role.' },
    { icon: ListChecks, title: 'Skill Gap Identification', description: 'Find skills mentioned in the job description that are missing from your resume.' },
    { icon: Lightbulb, title: 'Improvement Suggestions', description: 'Get useful insights to make your resume more relevant to the opportunity.' },
  ],
  ctaLabel: 'Continue as Candidate',
  ctaTo: '/role',
  ctaNote: 'A better understanding of your resume starts with the right insights.',
};

export const workflowSection = {
  id: 'how-it-works',
  title: 'How TalentIQ Works',
  description: 'Three focused steps from document upload to clear hiring and career decisions.',
  steps: [
    {
      icon: Layers,
      title: 'Upload Resumes & Role',
      description: 'Add a single resume or a full batch alongside your target job description.',
    },
    {
      icon: Scale,
      title: 'Evaluate Alignment',
      description: 'TalentIQ scores skills, experience, and qualifications against the role requirements.',
    },
    {
      icon: Target,
      title: 'Act with Clarity',
      description: 'Recruiters shortlist top matches immediately; candidates see exact gaps to improve.',
    },
  ],
};

export const footerTagline =
  'Explainable resume screening built for modern recruiting teams and job seekers.';

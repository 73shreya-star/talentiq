import HeroSection from './HeroSection.jsx';
import PortalSection from './PortalSection.jsx';
import HowItWorksSection from './HowItWorksSection.jsx';
import RecruiterPreview from './previews/RecruiterPreview.jsx';
import CandidatePreview from './previews/CandidatePreview.jsx';
import { recruiterSection, candidateSection } from '../../data/landingContent.js';

export default function LandingPage() {
  return (
    <>
      <HeroSection />
      <PortalSection config={recruiterSection} preview={<RecruiterPreview />} tone="muted" />
      <PortalSection config={candidateSection} preview={<CandidatePreview />} reverse tone="white" />
      <HowItWorksSection />
    </>
  );
}

import { ScanSearch } from 'lucide-react';

export default function Logo({ light = false }) {
  return (
    <span className={`logo ${light ? 'logo--light' : ''}`}>
      <span className="logo__mark" aria-hidden="true">
        <ScanSearch size={18} />
      </span>
      <span className="logo__text">TalentIQ</span>
    </span>
  );
}

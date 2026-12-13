/**
 * Circular compatibility score. Pure SVG, no image assets.
 * `value` is a percentage from 0 to 100.
 */
export default function ScoreRing({ value = 0, size = 112, stroke = 10, label = 'Match' }) {
  const clamped = Math.min(100, Math.max(0, value));
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference * (1 - clamped / 100);

  return (
    <div className="score-ring" style={{ width: size, height: size }} role="img" aria-label={`${clamped}% ${label}`}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden="true">
        <circle cx={size / 2} cy={size / 2} r={radius} className="score-ring__track" strokeWidth={stroke} fill="none" />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          className="score-ring__progress"
          strokeWidth={stroke}
          fill="none"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
        />
      </svg>
      <div className="score-ring__value">
        <strong>{clamped}%</strong>
        <small>{label}</small>
      </div>
    </div>
  );
}

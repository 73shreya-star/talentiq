/** Pill-shaped status label. */
export default function Badge({
  variant = 'neutral',
  uppercase = false,
  compact = false,
  icon: Icon,
  dot = false,
  children,
  className = '',
}) {
  const classes = [
    'badge',
    `badge--${variant}`,
    uppercase ? 'badge--uppercase' : '',
    compact ? 'badge--compact' : '',
    className,
  ]
    .filter(Boolean)
    .join(' ');

  return (
    <span className={classes}>
      {dot && <span className="badge__dot" aria-hidden="true" />}
      {Icon && <Icon size={15} aria-hidden="true" />}
      {children}
    </span>
  );
}

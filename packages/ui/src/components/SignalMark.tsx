/**
 * Signal-strength brand mark: three ascending bars in the signal color.
 * Fill and opacity ramp come from the .signal-mark styles. The favicon
 * (public/favicon.svg) mirrors this geometry as a static asset.
 */
export function SignalMark({ size = 22 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      aria-hidden="true"
      focusable="false"
      className="signal-mark"
    >
      <rect x="4" y="18" width="6" height="10" rx="2" className="signal-mark-bar-1" />
      <rect x="13" y="12" width="6" height="16" rx="2" className="signal-mark-bar-2" />
      <rect x="22" y="6" width="6" height="22" rx="2" className="signal-mark-bar-3" />
    </svg>
  )
}

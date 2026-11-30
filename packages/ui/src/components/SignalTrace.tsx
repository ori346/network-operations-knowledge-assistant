/**
 * Oscilloscope-style signal trace for the chat welcome screen. The line
 * draws itself once on load (see .signal-trace styles); with reduced
 * motion it renders fully drawn.
 */
export function SignalTrace() {
  return (
    <svg
      className="signal-trace"
      viewBox="0 0 640 56"
      role="presentation"
      aria-hidden="true"
      focusable="false"
    >
      <path className="signal-trace-baseline" d="M0 28 H640" />
      <path
        className="signal-trace-line"
        pathLength={1}
        d="M0 28 H96 L112 10 L128 46 L144 28 H240 L256 16 L272 40 L288 28 H384 L400 8 L416 48 L432 28 H528 L544 18 L560 38 L576 28 H640"
      />
    </svg>
  )
}

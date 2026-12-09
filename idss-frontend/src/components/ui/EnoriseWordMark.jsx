/**
 * EnoriseWordmark — inline SVG logo component.
 * Uses currentColor for the text so it adapts to light/dark.
 * The green accent bar is hardcoded to the brand green #8DC63F.
 *
 * Usage:
 *   <EnoriseWordmark />                  — default size
 *   <EnoriseWordmark className="h-5 w-auto" />
 *   <EnoriseWordmark collapsed />        — shows only the E mark
 */
export default function EnoriseWordmark({ className = 'h-7 w-auto', collapsed = false }) {
  if (collapsed) {
    return (
      <svg
        viewBox="0 0 28 32"
        className={className}
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-label="Enorise"
      >
        {/* Green accent bar */}
        <rect x="0" y="2" width="4" height="28" rx="2" fill="#8DC63F" />
        {/* Bold E */}
        <text
          x="9" y="24"
          fontFamily="'Syne', system-ui, sans-serif"
          fontWeight="800"
          fontSize="22"
          fill="currentColor"
        >E</text>
      </svg>
    )
  }

  return (
    <svg
      viewBox="0 0 148 28"
      className={className}
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-label="Enorise"
    >
      {/* Green accent bar — left edge, Enorise brand signature */}
      <rect x="0" y="2" width="4" height="24" rx="2" fill="#8DC63F" />
      {/* ENORISE wordmark */}
      <text
        x="12" y="21"
        fontFamily="'Syne', system-ui, sans-serif"
        fontWeight="800"
        fontSize="18"
        letterSpacing="3"
        fill="currentColor"
      >ENORISE</text>
    </svg>
  )
}

# Product Guidelines — PDF Merge

## Tone & Voice

- **Direct and functional** — No marketing language. Labels and messages should be clear and actionable.
- **Technical when needed** — Users choosing PDF/X-4 or PDF/A know what they mean. Don't over-explain standards; provide brief tooltips where helpful.
- **Bilingual-ready** — The primary interface language is English. Keep strings short and translatable.

## UI Philosophy

- **Task-focused** — The interface serves one workflow: upload → order → select format → merge → download. Every screen element should advance this flow.
- **Minimal JavaScript** — Htmx handles reactivity. No SPA framework, no client-side state management. Server renders HTML fragments.
- **Progressive disclosure** — Show the upload area first. Reveal ordering and format options only after files are uploaded. Show download only after processing completes.
- **Visual feedback** — Use DaisyUI loading indicators for processing state. Clearly distinguish between "in progress" and "complete" states.

## Design Principles

1. **One task, done well** — Resist feature creep. The app merges PDFs and converts formats. That's it.
2. **No accounts, no sign-up** — Sessions are anonymous and cookie-based. No auth layer.
3. **Respect the user's files** — Always give the user the choice to keep or delete their files when ending a session. Never auto-delete without consent.
4. **Offline-capable** — The tool runs entirely self-hosted. No CDN dependencies in production; bundle all assets.

## Component Standards

- **DaisyUI theme:** Use the custom `warm` / `warm-dark` themes (defined in `app/static/daisyui.css`). Warm neutrals with terracotta accent; system-aware dark mode via `data-theme` attribute toggled by the navbar button.
- **File list:** Show filename, file size, and a drag handle or up/down controls for reordering.
- **Format selector:** Dropdown or radio group with all supported formats. Group PDF/X variants under a sub-section.
- **Status indicators:** Use DaisyUI `alert` components for success/error states and `loading` for progress.
- **Buttons:** Primary action buttons (merge, download) should be visually prominent. Destructive actions (delete files, end session) should use warning/error styling with confirmation.

## Error Handling (UX)

- **Upload errors:** Show inline error per file (e.g., "Not a valid PDF", "File too large").
- **Processing errors:** Show the full error message from qpdf/Ghostscript in a collapsible detail block. Offer a "Retry" action.
- **Session errors:** If a session cookie references a missing `/data/<uuid>/` directory, start a new session gracefully.

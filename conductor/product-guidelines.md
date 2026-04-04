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

- **Theme & Aesthetic ("Premium Aurora"):** Prioritize a sleek dark mode featuring deep obsidian or midnight backgrounds paired with vibrant violet/indigo and cyan gradients for primary actions and accents. Avoid generic flat colors.
- **Typography:** Use modern web typography, specifically the `Inter` font via Google Fonts. Do not use browser defaults.
- **Styling Capabilities:** Embrace glassmorphism (translucent backgrounds with `backdrop-blur`) and smooth gradients for containers, backgrounds, and primary actions.
- **Micro-animations:** Ensure elements feel interactive and alive with subtle hover effects, active scale states, and smooth height transitions for progressive disclosure.
- **File list:** Show filename, file size, and a drag handle or up/down controls for reordering. Ensure list items have hover states and feel responsive to interaction.
- **Format selector:** Dropdown or radio group with all supported formats. Group PDF/X variants under a sub-section. Style with a premium, glassmorphic look.
- **Status indicators:** Use animated, vibrant indicators for progress and premium alert banners for success/error states instead of generic DaisyUI colors.
- **Buttons:** Primary action buttons (merge, download) should use vibrant gradients and hover glows. Destructive actions (delete files, end session) should be visually distinct but fit the premium dark aesthetic with confirmation.

## Error Handling (UX)

- **Upload errors:** Show inline error per file (e.g., "Not a valid PDF", "File too large").
- **Processing errors:** Show the full error message from qpdf/Ghostscript in a collapsible detail block. Offer a "Retry" action.
- **Session errors:** If a session cookie references a missing `/data/<uuid>/` directory, start a new session gracefully.

Create PART 1 of 2 for a self-contained HTML page (markup only — NO JavaScript).

Business Problem:
{{BUSINESS_PROBLEM}}

Project: {{PROJECT_NAME}} — {{TAGLINE}}

---
## Prior Pipeline Artifacts (user stories + api_spec for UI actions)
{{PRIOR_ARTIFACTS}}
---

{{DOMAIN_CONTRACT}}
---

## Implementation brief (from 07 coding prompts — wire UI to API spec paths)
{{CODING_PROMPT_SECTION}}
---

Output PART 1 only:
- Start with `<!DOCTYPE html>` and include `<head>` with Tailwind CDN
- Use indigo/sky/blue palette (indigo-600, sky-500). Do NOT use emerald green.
- Header with {{PROJECT_NAME}} and tagline
- Build all forms, tables, buttons, and sections needed for the API spec
- Give every interactive element a unique `id` (forms, inputs, lists, buttons, toast area)
- Use responsive Tailwind layout
- End after the main UI markup — do NOT include `<script>`, `</body>`, or `</html>`
- NEVER truncate mid-tag — close all HTML elements you open
- Output ONLY the HTML markup for part 1. No markdown fences. No explanations.
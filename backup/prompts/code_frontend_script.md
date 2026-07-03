Create PART 2 of 2 — the JavaScript for an HTML page already built in part 1.

Business Problem:
{{BUSINESS_PROBLEM}}

Project: {{PROJECT_NAME}} — {{TAGLINE}}

---
## Prior Pipeline Artifacts (user stories + api_spec — fetch paths must match)
{{PRIOR_ARTIFACTS}}
---

{{DOMAIN_CONTRACT}}
---

## Implementation brief (from 07 coding prompts)
{{CODING_PROMPT_SECTION}}
---

Output PART 2 only:
- Output a single complete `<script>...</script>` block
- Use `fetch()` against the exact API paths from DOMAIN CONTRACT (prefix `{{API_PREFIX}}`)
- Wire up all form submits, list loading, action buttons, and AI section from part 1
- Include loading states and success/error feedback
- Use `const API = ""` for same-origin requests
- Match element `id`s from the shell provided below
- Register `addEventListener('click', ...)` for EVERY `<button id="...">` in the shell
- Use exact API paths from the spec (including `/api/v1/...` if specified)
- NEVER truncate — must end with `</script>`
- Output ONLY the script block. No markdown fences. No explanations.

---
## Part 1 shell (element ids to wire up)
{{HTML_SHELL_EXCERPT}}
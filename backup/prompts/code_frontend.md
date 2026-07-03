Create a single, beautiful, self-contained HTML file for this exact business problem.

Business Problem:
{{BUSINESS_PROBLEM}}

Project: {{PROJECT_NAME}} — {{TAGLINE}}

Build the UI to satisfy the user stories and API spec below.

---
## Prior Pipeline Artifacts (implement exactly — do not contradict)
{{PRIOR_ARTIFACTS}}
---

Strict UI Requirements:
- Use Tailwind via CDN. Use indigo/sky/blue palette (indigo-600, sky-500). Do NOT use emerald green.
- Header shows {{PROJECT_NAME}} and the tagline
- Build forms, lists, and actions that match the API spec endpoints exactly
- Use `fetch()` against the real API paths from the spec (relative URLs like `/api/...`)
- Include loading states and success/error feedback (toasts or inline messages)
- If the API spec includes an AI endpoint, add a textarea + button section for it
- If the domain has approval/review workflows, show action buttons per row
- Fully responsive layout
- Prefer generating in two parts if the UI is large: markup first, then `<script>` block.
- NEVER truncate — must include complete `</script></body></html>` with all tags closed
- Output ONLY the complete standalone HTML starting with `<!DOCTYPE html>`. No markdown fences.
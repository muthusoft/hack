#!/usr/bin/env python3
"""
Code Quality Review Agent (Separate Runnable Script)
Usage:
    python review_agent.py ./generated/some-run/app

Scans the code folder and produces a quality report using checklist + LLM.
"""

import sys
from pathlib import Path
import litellm
import httpx

# Make console output reliable on Windows (cp1252 console vs UTF-8 content)
if hasattr(sys.stdout, "encoding") and sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Drop unsupported parameters early (needed for gpt-5 models)
litellm.drop_params = True

# Same LiteLLM config - copy from ailazza.py if needed
LITELLM_API_KEY = "sk-Tv5KWhn6rVDJ6y6y9VOdpg"  # AI-lazza default
LITELLM_MODEL = "openai/genailab-maas-gpt-5.4"
LITELLM_API_BASE = "https://genailab.tcs.in"
litellm.client_session = httpx.Client(verify=False)


def call_llm(prompt: str) -> str:
    messages = [{"role": "user", "content": prompt}]
    try:
        resp = litellm.completion(
            model=LITELLM_MODEL,
            messages=messages,
            api_key=LITELLM_API_KEY,
            api_base=LITELLM_API_BASE,
            max_tokens=3000,
        )
        return resp.choices[0].message.content.strip()
    except Exception as e:
        return f"LLM error: {e}"


CHECKLIST = """
Code Quality Checklist (SonarQube-style quality gates):
- Maintainability and modularity (routers, models, schemas separation)
- Readability and naming conventions
- Coding standards and duplication
- Exception handling and input validation
- Security considerations (SQL injection, secrets, role checks)
- Configuration handling (LITELLM_API_KEY placeholder, env vars)
- Database access quality (ORM usage, transactions, indexes)
- Test readiness and testability
- Traceability to specifications (endpoints, entities, workflows)
- AI integration quality (LiteLLM calls, error handling, guardrails)
- Frontend quality (wireframe alignment, API wiring, UX feedback)
"""

def review_code(target_path: Path) -> str:
    files_content = []
    for p in sorted(target_path.rglob("*")):
        if not p.is_file() or p.suffix not in (".py", ".html", ".yaml", ".md"):
            continue
        if "__pycache__" in p.parts or p.suffix == ".db":
            continue
        try:
            raw = p.read_text(encoding="utf-8", errors="ignore")
            # Read full source for app code; truncate only large markdown/yaml
            if p.suffix in (".py", ".html"):
                content = raw
            else:
                content = raw[:4000]
            files_content.append(f"--- {p.relative_to(target_path)} ---\n{content}\n")
        except Exception:
            pass

    combined = "\n".join(files_content)
    if len(combined) > 48000:
        combined = combined[:48000] + "\n\n[... output truncated for LLM context ...]"

    prompt = f"""You are a strict senior code reviewer.

{CHECKLIST}

Target code location: {target_path}

Here is the code:

{combined}

Produce a clean report with:

## Overall Score (out of 100)

## Checklist-Wise Findings
(One subsection per checklist category with Pass/Partial/Fail and evidence)

## Severity-Wise Observations
- Critical
- High
- Medium
- Low

## Improvement Recommendations (top 8, prioritized)

## Submission Readiness Perspective
(Overall quality gate: Ready / Needs Work / Not Ready — with rationale)

Be honest and specific. Align with SonarQube-style quality gate thinking.
"""

    return call_llm(prompt)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python review_agent.py <path-to-generated-app-or-code-folder>")
        sys.exit(1)

    target = Path(sys.argv[1]).resolve()
    if not target.exists():
        print(f"Path not found: {target}")
        sys.exit(1)

    print(f"Reviewing: {target}")
    report = review_code(target)

    output_file = target.parent / "code_quality_review.md"
    output_file.write_text(f"# Code Quality Review\n\nGenerated for: {target}\n\n{report}", encoding="utf-8")

    print(f"\n[OK] Review complete. Report saved to: {output_file}\n")
    print(report[:2000])  # show preview in console

"""LiteLLM integration for missing-document checks, reminders, and readiness summaries."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

from backend.config import LITELLM_API_BASE, LITELLM_API_KEY, LITELLM_MODEL

_litellm: Any = None

MISSING_DOC_SYSTEM = (
    "You are a retail banking loan operations assistant. Review application checklist status "
    "and identify which required documents are still missing or incomplete. Do not validate "
    "file content, legibility, or authenticity. Respond with JSON only."
)

REMINDER_SYSTEM = (
    "You are a professional retail banking communications specialist. Draft polite customer "
    "reminders for missing loan documents. Use formal banking tone."
)

READINESS_SYSTEM = (
    "You are a loan operations reviewer. Summarize document completeness and readiness "
    "for credit review. Be factual and structured."
)


def _sanitize_ssl_env() -> None:
    """Remove broken corporate SSL cert env vars that break httpx/litellm on import."""
    for key in ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"):
        path = os.environ.get(key)
        if path and not Path(path).is_file():
            os.environ.pop(key, None)


def _get_litellm():
    global _litellm
    if _litellm is None:
        _sanitize_ssl_env()
        import httpx
        import litellm

        litellm.client_session = httpx.Client(verify=False)
        _litellm = litellm
    return _litellm


def _completion(prompt: str, system: str, max_tokens: int = 2048) -> str:
    litellm = _get_litellm()
    response = litellm.completion(
        model=LITELLM_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        api_key=LITELLM_API_KEY,
        api_base=LITELLM_API_BASE,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content.strip()


def _extract_json(text: str) -> dict:
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        raise ValueError("LLM response did not contain JSON")
    return json.loads(match.group())


def generate_missing_document_check(
    *,
    applicant_name: str,
    application_ref: str,
    loan_product: str,
    employment_type: str,
    checklist_lines: str,
    uploaded_lines: str,
) -> dict:
    prompt = f"""Review this loan application's document checklist and identify gaps.

Applicant: {applicant_name}
Application Reference: {application_ref}
Loan Product: {loan_product}
Employment Type: {employment_type}

Required Checklist (authoritative — do not invent extra requirements):
{checklist_lines}

Uploaded Documents Register:
{uploaded_lines or "None uploaded yet."}

Your task is ONLY to determine what is missing or incomplete relative to the checklist.
Do NOT evaluate document quality, legibility, name match, or file content.

Return JSON:
{{
  "all_mandatory_satisfied": true | false,
  "missing_documents": ["document type names still not received"],
  "partial_documents": [
    {{"document_type": "string", "received_count": 0, "required_count": 0, "note": "string"}}
  ],
  "received_documents": ["document type names already received"],
  "summary": "2-4 sentence overview for the loan officer",
  "recommendation": "next action to collect missing items"
}}"""
    try:
        raw = _completion(prompt, MISSING_DOC_SYSTEM, max_tokens=1000)
        data = _extract_json(raw)
        return {
            "all_mandatory_satisfied": bool(data.get("all_mandatory_satisfied", False)),
            "missing_documents": data.get("missing_documents", []),
            "partial_documents": data.get("partial_documents", []),
            "received_documents": data.get("received_documents", []),
            "summary": data.get("summary", "Missing document check completed."),
            "recommendation": data.get("recommendation", ""),
            "model_id": LITELLM_MODEL,
            "raw_response": raw,
        }
    except Exception as exc:
        return _fallback_missing_document_check(checklist_lines, str(exc))


def _fallback_missing_document_check(checklist_lines: str, error: str) -> dict:
    missing: list[str] = []
    partial: list[dict] = []
    received: list[str] = []
    for line in checklist_lines.splitlines():
        text = line.strip().lstrip("- ")
        if not text:
            continue
        name = text.split(":", 1)[0].strip()
        if "Missing" in text:
            missing.append(name)
        elif "received" in text:
            try:
                received_part = text.split("received", 1)[1].strip()
                counts = received_part.strip("()").split("/")
                got, need = int(counts[0]), int(counts[1])
                if got >= need:
                    received.append(name)
                else:
                    partial.append(
                        {
                            "document_type": name,
                            "received_count": got,
                            "required_count": need,
                            "note": f"Only {got} of {need} received.",
                        }
                    )
            except (ValueError, IndexError):
                received.append(name)
    return {
        "all_mandatory_satisfied": not missing and not partial,
        "missing_documents": missing,
        "partial_documents": partial,
        "received_documents": received,
        "summary": (
            f"Rule-based checklist review (LLM unavailable: {error[:120]}). "
            f"{len(missing)} missing, {len(partial)} partial."
        ),
        "recommendation": "Collect missing documents listed above from the customer.",
        "model_id": "fallback-checklist",
        "raw_response": None,
    }


def evaluate_document(
    *,
    applicant_name: str,
    document_type: str,
    file_name: str,
    employment_type: str,
    loan_product: str,
    file_excerpt: str = "",
) -> dict:
    prompt = f"""Evaluate this loan document submission.

Applicant: {applicant_name}
Loan Product: {loan_product}
Employment Type: {employment_type}
Document Type Required: {document_type}
Uploaded File Name: {file_name}
File Content Excerpt (if any): {file_excerpt or "[metadata only — infer from filename and type]"}

Return JSON:
{{
  "validation_status": "Valid" | "Invalid" | "Pending Review" | "Re-Submission Required",
  "remarks": "string",
  "rule_outcomes": [
    {{"rule": "legibility", "passed": true, "note": "..."}},
    {{"rule": "recency", "passed": true, "note": "..."}},
    {{"rule": "name_match", "passed": true, "note": "..."}},
    {{"rule": "format", "passed": true, "note": "..."}}
  ],
  "confidence": 0.0-1.0,
  "recommendation": "brief action for loan officer"
}}"""
    try:
        raw = _completion(prompt, DOC_EVAL_SYSTEM, max_tokens=1200)
        data = _extract_json(raw)
        status = data.get("validation_status", "Pending Review")
        if status not in {"Valid", "Invalid", "Pending Review", "Re-Submission Required"}:
            status = "Pending Review"
        return {
            "validation_status": status,
            "remarks": data.get("remarks", "LLM evaluation completed."),
            "rule_outcomes": data.get("rule_outcomes", []),
            "recommendation": data.get("recommendation", ""),
            "confidence": data.get("confidence", 0.7),
            "model_id": LITELLM_MODEL,
            "raw_response": raw,
        }
    except Exception as exc:
        return _fallback_document_eval(document_type, file_name, str(exc))


def _fallback_document_eval(document_type: str, file_name: str, error: str) -> dict:
    lower = file_name.lower()
    status = "Pending Review"
    remarks = f"Rule-based pre-check (LLM unavailable: {error[:120]}). Manual review required."
    if any(ext in lower for ext in (".exe", ".bat", ".sh")):
        status = "Invalid"
        remarks = "Unsupported executable file type."
    elif document_type.lower() in lower or any(
        k in lower for k in ("kyc", "aadhaar", "salary", "bank", "address", "statement")
    ):
        status = "Pending Review"
        remarks = "Filename appears consistent with document type; awaiting manual confirmation."
    return {
        "validation_status": status,
        "remarks": remarks,
        "rule_outcomes": [{"rule": "fallback", "passed": status != "Invalid", "note": remarks}],
        "recommendation": "Review document manually if LLM evaluation failed.",
        "confidence": 0.4,
        "model_id": "fallback-rules",
        "raw_response": None,
    }


def generate_reminder_draft(
    *,
    applicant_name: str,
    application_ref: str,
    pending_documents: list[str],
    checklist_summary: str,
    uploaded_summary: str,
    due_date: str,
    language: str = "English",
) -> dict:
    pending = "\n".join(f"- {d}" for d in pending_documents) or "- None (all mandatory documents received)"
    prompt = f"""Draft a customer reminder email for missing loan documents.

Applicant: {applicant_name}
Application Reference: {application_ref}
Suggested Due Date: {due_date}
Language: {language}

Required Checklist (authoritative):
{checklist_summary}

Already Uploaded by Customer:
{uploaded_summary or "None uploaded yet."}

Documents Still Required from Customer (use ONLY this list — do not mention uploaded items):
{pending}

Rules:
- Mention ONLY documents the customer still needs to submit.
- Do NOT ask for documents already uploaded (even if marked Pending Review internally).
- For partial requirements (e.g. salary slips), state exactly how many more are needed.
- Include greeting, bulleted pending items, submission instructions, professional closing.
- Do not invent account numbers. Keep under 250 words."""
    try:
        content = _completion(prompt, REMINDER_SYSTEM, max_tokens=800)
        return {
            "content": content,
            "model_id": LITELLM_MODEL,
            "pending_documents": pending_documents,
        }
    except Exception as exc:
        pending_text = ", ".join(pending_documents) or "required documents"
        content = (
            f"Dear {applicant_name},\n\n"
            f"Re: Loan Application {application_ref}\n\n"
            f"We are awaiting the following documents:\n"
            f"{pending}\n\n"
            f"Please submit by {due_date} to avoid processing delays.\n\n"
            f"Regards,\nRetail Banking Operations\n"
            f"[Fallback draft — LLM error: {exc}]"
        )
        return {
            "content": content,
            "model_id": "fallback-template",
            "pending_documents": pending_documents,
        }


def generate_readiness_summary(
    *,
    applicant_name: str,
    application_ref: str,
    checklist_summary: str,
    validation_summary: str,
) -> dict:
    prompt = f"""Produce a readiness summary for a loan reviewer.

Applicant: {applicant_name}
Application Reference: {application_ref}

Checklist Status:
{checklist_summary}

Validation Summary:
{validation_summary}

Provide:
1. Executive summary (3-5 sentences)
2. Completed items
3. Pending/risk items
4. Recommendation: Ready for Review | Not Ready | Needs Customer Action
Return plain text with clear section headers."""
    try:
        content = _completion(prompt, READINESS_SYSTEM, max_tokens=1500)
        rec = "Not Ready"
        if "ready for review" in content.lower():
            rec = "Ready for Review"
        elif "customer action" in content.lower():
            rec = "Needs Customer Action"
        return {"content": content, "recommendation": rec, "model_id": LITELLM_MODEL}
    except Exception as exc:
        content = (
            f"Readiness Summary — {application_ref}\n\n"
            f"Applicant: {applicant_name}\n\n"
            f"{checklist_summary}\n\n"
            f"{validation_summary}\n\n"
            f"[Fallback summary — LLM error: {exc}]"
        )
        return {"content": content, "recommendation": "Manual Review Required", "model_id": "fallback-template"}
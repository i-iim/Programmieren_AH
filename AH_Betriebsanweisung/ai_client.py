from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


PLACEHOLDER_PROVIDER = "internal-ai-placeholder"
PLACEHOLDER_MODEL = "not-connected"


def build_preload_prompt(setup_values: dict[str, str]) -> str:
    return "\n".join(
        [
            "You are an internal AI document assistant.",
            "Collect the missing information before producing structured JSON for a DOCX document.",
            "",
            f"Project name: {setup_values.get('project_name', '')}",
            f"Department: {setup_values.get('department', '')}",
            f"Document type: {setup_values.get('document_type', '')}",
            f"Target audience: {setup_values.get('target_audience', '')}",
            f"Additional context: {setup_values.get('additional_context', '')}",
            "",
            "When enough information is available, return a structured JSON document payload.",
        ]
    )


def call_internal_ai_api_placeholder(
    messages: list[dict[str, Any]],
    setup_values: dict[str, str],
    uploaded_files: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Placeholder for the future internal AI REST API call.

    Replace this function body with a real HTTP client when the internal model API is ready.
    Keep the return shape stable so the Streamlit UI, persistence, and DOCX generator do not care
    whether the response came from mock logic or a deployed model endpoint.
    """
    uploaded_files = uploaded_files or []
    user_messages = [message for message in messages if message["role"] == "user"]
    user_count = len(user_messages)
    conversation_text = "\n".join(message["content"] for message in user_messages)

    follow_up_questions = [
        "Thanks. What is the main outcome this document should achieve, and which sections must it include?",
        "Which requirements, constraints, risks, or compliance points must be reflected?",
        "Who should review or approve the document, and what would make the final version complete?",
    ]

    ready_for_document = user_count >= 3 or ("generate" in conversation_text.lower() and len(conversation_text) > 180)
    if not ready_for_document:
        question = follow_up_questions[min(max(user_count - 1, 0), len(follow_up_questions) - 1)]
        return {
            "assistant_message": question,
            "ready_for_document": False,
            "structured_document": None,
            "raw_response": {
                "mode": "placeholder_follow_up",
                "missing_information_step": user_count,
                "generated_at": datetime.now(timezone.utc).isoformat(),
            },
        }

    structured_document = build_structured_document_payload(setup_values, messages, uploaded_files)
    return {
        "assistant_message": (
            "I have enough information for the prototype payload. "
            "You can generate the DOCX now, or add more details first."
        ),
        "ready_for_document": True,
        "structured_document": structured_document,
        "raw_response": {
            "mode": "placeholder_structured_json",
            "generated_at": datetime.now(timezone.utc).isoformat(),
        },
    }


def build_structured_document_payload(
    setup_values: dict[str, str],
    messages: list[dict[str, Any]],
    uploaded_files: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    uploaded_files = uploaded_files or []
    user_messages = [message["content"].strip() for message in messages if message["role"] == "user"]
    conversation_text = "\n\n".join(user_messages).strip()
    summary = conversation_text[:900] if conversation_text else "No conversation details have been added yet."

    return {
        "title": f"{setup_values.get('document_type', 'Document')} - {setup_values.get('project_name', 'Untitled project')}",
        "project_name": setup_values.get("project_name", ""),
        "department": setup_values.get("department", ""),
        "document_type": setup_values.get("document_type", ""),
        "target_audience": setup_values.get("target_audience", ""),
        "summary": summary,
        "sections": [
            {
                "heading": "Purpose",
                "body": (
                    "This section summarizes the intended purpose based on the setup data and chat history. "
                    "A real AI response will replace this placeholder wording later."
                ),
                "items": [
                    f"Project: {setup_values.get('project_name', '')}",
                    f"Department: {setup_values.get('department', '')}",
                    f"Audience: {setup_values.get('target_audience', '')}",
                ],
            },
            {
                "heading": "Collected Information",
                "body": summary,
                "items": [],
            },
            {
                "heading": "Open Points",
                "body": "Review these points before using the generated document as a final business artifact.",
                "items": [
                    "Replace the placeholder AI client with the internal REST API client.",
                    "Review the generated content for completeness and correctness.",
                    "Connect uploaded images to a future vision model analysis workflow.",
                ],
            },
        ],
        "uploaded_images": [
            {
                "original_filename": file_info.get("original_filename", ""),
                "stored_filename": file_info.get("stored_filename", ""),
                "analysis_status": file_info.get("analysis_status", "not_analyzed"),
            }
            for file_info in uploaded_files
        ],
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "placeholder",
    }


def analyze_image_with_vision_placeholder(uploaded_file: dict[str, Any]) -> dict[str, Any]:
    """Placeholder for a future vision model API call."""
    return {
        "status": "placeholder",
        "message": "Image analysis is not implemented yet.",
        "file": uploaded_file.get("original_filename"),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }

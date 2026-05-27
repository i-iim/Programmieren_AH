from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import streamlit as st

from ai_client import (
    PLACEHOLDER_MODEL,
    PLACEHOLDER_PROVIDER,
    analyze_image_with_vision_placeholder,
    build_preload_prompt,
    call_internal_ai_api_placeholder,
)
from config import DATABASE_PATH, GENERATED_DOCS_DIR, TEMPLATE_PATH, UPLOADS_DIR, ensure_directories
from database import (
    add_message,
    create_session_record,
    get_session_record,
    init_db,
    list_ai_calls,
    list_generated_documents,
    list_messages,
    list_uploaded_files,
    record_ai_call,
    record_generated_document,
    record_uploaded_file,
    update_uploaded_file_analysis,
)
from docx_generator import generate_docx_for_session
from storage import save_uploaded_image


def setup_values_from_session(session_record: dict[str, Any]) -> dict[str, str]:
    return {
        "project_name": session_record["project_name"],
        "department": session_record["department"],
        "document_type": session_record["document_type"],
        "target_audience": session_record["target_audience"],
        "additional_context": session_record.get("additional_context", ""),
    }


def render_setup_sidebar() -> None:
    with st.sidebar:
        st.header("Setup")
        with st.form("setup_form"):
            project_name = st.text_input("Project name", value="Example project")
            department = st.text_input("Department", value="Operations")
            document_type = st.selectbox(
                "Document type",
                ["Work instruction", "Policy", "Process description", "Safety instruction", "Meeting brief"],
            )
            target_audience = st.text_input("Target audience", value="Internal users")
            additional_context = st.text_area("Additional context", height=120)
            submitted = st.form_submit_button("Start new session")

        if submitted:
            setup_values = {
                "project_name": project_name.strip() or "Untitled project",
                "department": department.strip() or "Unspecified department",
                "document_type": document_type,
                "target_audience": target_audience.strip() or "Internal users",
                "additional_context": additional_context.strip(),
            }
            preload_prompt = build_preload_prompt(setup_values)
            session_record = create_session_record(setup_values, preload_prompt)
            add_message(session_record["id"], "system", preload_prompt)
            st.session_state["session_id"] = session_record["id"]
            st.session_state.pop("structured_document", None)
            st.session_state.pop("last_generated_document_id", None)
            st.rerun()

        session_id = st.session_state.get("session_id")
        if session_id:
            st.caption(f"Session: {session_id}")


def render_chat_section(session_id: str, setup_values: dict[str, str]) -> None:
    st.subheader("Chat")
    messages = list_messages(session_id)
    system_messages = [message for message in messages if message["role"] == "system"]

    if system_messages:
        with st.expander("Initial prompt", expanded=False):
            st.code(system_messages[0]["content"])

    for message in messages:
        if message["role"] == "system":
            continue
        with st.chat_message(message["role"]):
            st.write(message["content"])

    user_prompt = st.chat_input("Message the assistant")
    if user_prompt:
        add_message(session_id, "user", user_prompt)
        history = list_messages(session_id)
        uploads = list_uploaded_files(session_id)
        request_payload = {
            "messages": history,
            "setup": setup_values,
            "uploaded_files": uploads,
        }

        started = time.perf_counter()
        try:
            response = call_internal_ai_api_placeholder(history, setup_values, uploads)
            status = "success"
        except Exception as exc:
            response = {
                "assistant_message": f"Placeholder AI call failed: {exc}",
                "ready_for_document": False,
                "structured_document": None,
                "raw_response": {"error": str(exc)},
            }
            status = "error"

        latency_ms = int((time.perf_counter() - started) * 1000)
        record_ai_call(
            session_id=session_id,
            provider=PLACEHOLDER_PROVIDER,
            model=PLACEHOLDER_MODEL,
            status=status,
            request_payload=request_payload,
            response_payload=response,
            latency_ms=latency_ms,
        )
        add_message(session_id, "assistant", response["assistant_message"])

        if response.get("ready_for_document") and response.get("structured_document"):
            st.session_state["structured_document"] = response["structured_document"]

        st.rerun()


def render_upload_section(session_id: str) -> None:
    st.subheader("Images")
    uploaded_images = st.file_uploader(
        "Upload images",
        type=["bmp", "gif", "jpeg", "jpg", "png", "tif", "tiff", "webp"],
        accept_multiple_files=True,
    )

    if uploaded_images and st.button("Save uploads"):
        saved_count = 0
        for uploaded_image in uploaded_images:
            file_info = save_uploaded_image(uploaded_image, session_id)
            record_uploaded_file(session_id, file_info)
            saved_count += 1
        st.success(f"Saved {saved_count} image(s).")

    uploads = list_uploaded_files(session_id)
    if not uploads:
        st.info("No images uploaded yet.")
        return

    for upload in uploads:
        cols = st.columns([3, 2, 2])
        cols[0].write(upload["original_filename"])
        cols[1].write(f"{upload['size_bytes']} bytes")
        cols[2].write(upload["analysis_status"])
        if st.button("Run placeholder analysis", key=f"analyze_{upload['id']}"):
            result = analyze_image_with_vision_placeholder(upload)
            update_uploaded_file_analysis(upload["id"], "placeholder_complete", result)
            st.rerun()


def render_document_section(session_id: str, setup_values: dict[str, str]) -> None:
    st.subheader("Document")

    structured_document = st.session_state.get("structured_document")
    if structured_document:
        st.success("Structured JSON is available from the AI placeholder.")
        with st.expander("Structured JSON", expanded=False):
            st.json(structured_document)
    else:
        st.info("Generation will use a mock structured payload until the chat has enough information.")

    if st.button("Generate DOCX"):
        messages = list_messages(session_id)
        uploads = list_uploaded_files(session_id)
        output_path, payload, template_path = generate_docx_for_session(
            session_id=session_id,
            setup_values=setup_values,
            messages=messages,
            structured_document=structured_document,
            uploaded_files=uploads,
        )
        document_record = record_generated_document(
            session_id=session_id,
            file_name=output_path.name,
            file_path=str(output_path),
            template_path=str(template_path),
            document_type=setup_values["document_type"],
            structured_payload=payload,
        )
        st.session_state["last_generated_document_id"] = document_record["id"]
        st.success("DOCX generated.")

    documents = list_generated_documents(session_id)
    if not documents:
        return

    st.write("Generated files")
    for document in documents:
        path = Path(document["file_path"])
        cols = st.columns([3, 2])
        cols[0].write(document["file_name"])
        if path.exists():
            cols[1].download_button(
                label="Download",
                data=path.read_bytes(),
                file_name=document["file_name"],
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                key=f"download_{document['id']}",
            )
        else:
            cols[1].warning("Missing file")


def render_traceability_section(session_id: str, session_record: dict[str, Any]) -> None:
    st.subheader("Traceability")
    st.json(
        {
            "session": session_record,
            "database": str(DATABASE_PATH),
            "template": str(TEMPLATE_PATH),
            "uploads": str(UPLOADS_DIR),
            "generated_documents": str(GENERATED_DOCS_DIR),
        }
    )

    with st.expander("Messages", expanded=False):
        st.dataframe(list_messages(session_id), use_container_width=True)
    with st.expander("AI calls", expanded=False):
        st.dataframe(list_ai_calls(session_id), use_container_width=True)
    with st.expander("Uploaded files", expanded=False):
        st.dataframe(list_uploaded_files(session_id), use_container_width=True)
    with st.expander("Generated documents", expanded=False):
        st.dataframe(list_generated_documents(session_id), use_container_width=True)


def main() -> None:
    ensure_directories()
    init_db()

    st.set_page_config(page_title="AI Document Assistant", layout="wide")
    st.title("AI Document Assistant")

    render_setup_sidebar()

    session_id = st.session_state.get("session_id")
    if not session_id:
        st.info("Start a session in the sidebar.")
        return

    session_record = get_session_record(session_id)
    if not session_record:
        st.warning("Session not found. Start a new session in the sidebar.")
        st.session_state.pop("session_id", None)
        return

    setup_values = setup_values_from_session(session_record)
    cols = st.columns(4)
    cols[0].metric("Project", setup_values["project_name"])
    cols[1].metric("Department", setup_values["department"])
    cols[2].metric("Type", setup_values["document_type"])
    cols[3].metric("Audience", setup_values["target_audience"])

    chat_tab, images_tab, document_tab, trace_tab = st.tabs(["Chat", "Images", "Document", "Traceability"])
    with chat_tab:
        render_chat_section(session_id, setup_values)
    with images_tab:
        render_upload_section(session_id)
    with document_tab:
        render_document_section(session_id, setup_values)
    with trace_tab:
        render_traceability_section(session_id, session_record)


if __name__ == "__main__":
    main()

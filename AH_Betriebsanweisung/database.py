from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator
from uuid import uuid4

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker

from config import DATABASE_PATH, ensure_directories


Base = declarative_base()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


engine = create_engine(
    f"sqlite:///{DATABASE_PATH}",
    connect_args={"check_same_thread": False},
    future=True,
)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)


class SessionRecord(Base):
    __tablename__ = "sessions"

    id = Column(String(36), primary_key=True)
    project_name = Column(String(255), nullable=False)
    department = Column(String(255), nullable=False)
    document_type = Column(String(255), nullable=False)
    target_audience = Column(String(255), nullable=False)
    additional_context = Column(Text, nullable=True)
    preload_prompt = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    messages = relationship("MessageRecord", back_populates="session", cascade="all, delete-orphan")
    ai_calls = relationship("AICallRecord", back_populates="session", cascade="all, delete-orphan")
    uploaded_files = relationship("UploadedFileRecord", back_populates="session", cascade="all, delete-orphan")
    generated_documents = relationship(
        "GeneratedDocumentRecord", back_populates="session", cascade="all, delete-orphan"
    )


class MessageRecord(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=False, index=True)
    role = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    session = relationship("SessionRecord", back_populates="messages")


class AICallRecord(Base):
    __tablename__ = "ai_calls"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=False, index=True)
    provider = Column(String(255), nullable=False)
    model = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False)
    latency_ms = Column(Integer, nullable=True)
    prompt_preview = Column(Text, nullable=True)
    response_preview = Column(Text, nullable=True)
    request_payload = Column(JSON, nullable=True)
    response_payload = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    session = relationship("SessionRecord", back_populates="ai_calls")


class UploadedFileRecord(Base):
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=False, index=True)
    original_filename = Column(String(500), nullable=False)
    stored_filename = Column(String(500), nullable=False)
    file_path = Column(Text, nullable=False)
    mime_type = Column(String(255), nullable=True)
    size_bytes = Column(Integer, nullable=False)
    analysis_status = Column(String(50), nullable=False, default="not_analyzed")
    analysis_result = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    session = relationship("SessionRecord", back_populates="uploaded_files")


class GeneratedDocumentRecord(Base):
    __tablename__ = "generated_documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("sessions.id"), nullable=False, index=True)
    file_name = Column(String(500), nullable=False)
    file_path = Column(Text, nullable=False)
    template_path = Column(Text, nullable=False)
    document_type = Column(String(255), nullable=False)
    structured_payload = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    session = relationship("SessionRecord", back_populates="generated_documents")


def init_db() -> None:
    ensure_directories()
    Base.metadata.create_all(engine)


@contextmanager
def db_session() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def _dt(value: datetime | None) -> str | None:
    return value.isoformat() if value else None


def _session_to_dict(record: SessionRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "project_name": record.project_name,
        "department": record.department,
        "document_type": record.document_type,
        "target_audience": record.target_audience,
        "additional_context": record.additional_context or "",
        "preload_prompt": record.preload_prompt,
        "status": record.status,
        "created_at": _dt(record.created_at),
        "updated_at": _dt(record.updated_at),
    }


def _message_to_dict(record: MessageRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "session_id": record.session_id,
        "role": record.role,
        "content": record.content,
        "created_at": _dt(record.created_at),
    }


def _upload_to_dict(record: UploadedFileRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "session_id": record.session_id,
        "original_filename": record.original_filename,
        "stored_filename": record.stored_filename,
        "file_path": record.file_path,
        "mime_type": record.mime_type,
        "size_bytes": record.size_bytes,
        "analysis_status": record.analysis_status,
        "analysis_result": record.analysis_result,
        "created_at": _dt(record.created_at),
    }


def _document_to_dict(record: GeneratedDocumentRecord) -> dict[str, Any]:
    return {
        "id": record.id,
        "session_id": record.session_id,
        "file_name": record.file_name,
        "file_path": record.file_path,
        "template_path": record.template_path,
        "document_type": record.document_type,
        "structured_payload": record.structured_payload,
        "created_at": _dt(record.created_at),
    }


def create_session_record(setup_values: dict[str, str], preload_prompt: str) -> dict[str, Any]:
    with db_session() as db:
        record = SessionRecord(
            id=str(uuid4()),
            project_name=setup_values["project_name"],
            department=setup_values["department"],
            document_type=setup_values["document_type"],
            target_audience=setup_values["target_audience"],
            additional_context=setup_values.get("additional_context", ""),
            preload_prompt=preload_prompt,
            status="active",
        )
        db.add(record)
        db.flush()
        return _session_to_dict(record)


def get_session_record(session_id: str) -> dict[str, Any] | None:
    with db_session() as db:
        record = db.get(SessionRecord, session_id)
        return _session_to_dict(record) if record else None


def touch_session(session_id: str) -> None:
    with db_session() as db:
        record = db.get(SessionRecord, session_id)
        if record:
            record.updated_at = utc_now()


def add_message(session_id: str, role: str, content: str) -> dict[str, Any]:
    with db_session() as db:
        message = MessageRecord(session_id=session_id, role=role, content=content)
        db.add(message)
        session = db.get(SessionRecord, session_id)
        if session:
            session.updated_at = utc_now()
        db.flush()
        return _message_to_dict(message)


def list_messages(session_id: str) -> list[dict[str, Any]]:
    with db_session() as db:
        rows = (
            db.query(MessageRecord)
            .filter(MessageRecord.session_id == session_id)
            .order_by(MessageRecord.created_at.asc(), MessageRecord.id.asc())
            .all()
        )
        return [_message_to_dict(row) for row in rows]


def record_ai_call(
    session_id: str,
    provider: str,
    model: str,
    status: str,
    request_payload: dict[str, Any],
    response_payload: dict[str, Any],
    latency_ms: int | None,
) -> dict[str, Any]:
    with db_session() as db:
        call = AICallRecord(
            session_id=session_id,
            provider=provider,
            model=model,
            status=status,
            latency_ms=latency_ms,
            prompt_preview=str(request_payload)[:1000],
            response_preview=str(response_payload)[:1000],
            request_payload=request_payload,
            response_payload=response_payload,
        )
        db.add(call)
        db.flush()
        return {
            "id": call.id,
            "session_id": call.session_id,
            "provider": call.provider,
            "model": call.model,
            "status": call.status,
            "latency_ms": call.latency_ms,
            "created_at": _dt(call.created_at),
        }


def record_uploaded_file(session_id: str, file_info: dict[str, Any]) -> dict[str, Any]:
    with db_session() as db:
        upload = UploadedFileRecord(
            session_id=session_id,
            original_filename=file_info["original_filename"],
            stored_filename=file_info["stored_filename"],
            file_path=file_info["file_path"],
            mime_type=file_info.get("mime_type"),
            size_bytes=file_info["size_bytes"],
        )
        db.add(upload)
        session = db.get(SessionRecord, session_id)
        if session:
            session.updated_at = utc_now()
        db.flush()
        return _upload_to_dict(upload)


def list_uploaded_files(session_id: str) -> list[dict[str, Any]]:
    with db_session() as db:
        rows = (
            db.query(UploadedFileRecord)
            .filter(UploadedFileRecord.session_id == session_id)
            .order_by(UploadedFileRecord.created_at.desc(), UploadedFileRecord.id.desc())
            .all()
        )
        return [_upload_to_dict(row) for row in rows]


def update_uploaded_file_analysis(
    upload_id: int,
    analysis_status: str,
    analysis_result: dict[str, Any],
) -> None:
    with db_session() as db:
        upload = db.get(UploadedFileRecord, upload_id)
        if upload:
            upload.analysis_status = analysis_status
            upload.analysis_result = analysis_result


def record_generated_document(
    session_id: str,
    file_name: str,
    file_path: str,
    template_path: str,
    document_type: str,
    structured_payload: dict[str, Any],
) -> dict[str, Any]:
    with db_session() as db:
        document = GeneratedDocumentRecord(
            session_id=session_id,
            file_name=file_name,
            file_path=file_path,
            template_path=template_path,
            document_type=document_type,
            structured_payload=structured_payload,
        )
        db.add(document)
        session = db.get(SessionRecord, session_id)
        if session:
            session.updated_at = utc_now()
        db.flush()
        return _document_to_dict(document)


def list_generated_documents(session_id: str) -> list[dict[str, Any]]:
    with db_session() as db:
        rows = (
            db.query(GeneratedDocumentRecord)
            .filter(GeneratedDocumentRecord.session_id == session_id)
            .order_by(GeneratedDocumentRecord.created_at.desc(), GeneratedDocumentRecord.id.desc())
            .all()
        )
        return [_document_to_dict(row) for row in rows]


def list_ai_calls(session_id: str) -> list[dict[str, Any]]:
    with db_session() as db:
        rows = (
            db.query(AICallRecord)
            .filter(AICallRecord.session_id == session_id)
            .order_by(AICallRecord.created_at.desc(), AICallRecord.id.desc())
            .all()
        )
        return [
            {
                "id": row.id,
                "session_id": row.session_id,
                "provider": row.provider,
                "model": row.model,
                "status": row.status,
                "latency_ms": row.latency_ms,
                "prompt_preview": row.prompt_preview,
                "response_preview": row.response_preview,
                "created_at": _dt(row.created_at),
            }
            for row in rows
        ]

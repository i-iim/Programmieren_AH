Built the prototype and left it running locally at:

`http://127.0.0.1:8501`

Key pieces are in place:

- Streamlit UI in [app.py](c:/Users/Max%20Nothacker/OneDrive/Desktop/Sonstiges/Programmierung/Programmieren_AH/AH_Betriebsanweisung/app.py:244)
- SQLite/SQLAlchemy models for sessions, messages, AI calls, uploads, and generated docs in [database.py](c:/Users/Max%20Nothacker/OneDrive/Desktop/Sonstiges/Programmierung/Programmieren_AH/AH_Betriebsanweisung/database.py:29)
- AI and vision placeholders in [ai_client.py](c:/Users/Max%20Nothacker/OneDrive/Desktop/Sonstiges/Programmierung/Programmieren_AH/AH_Betriebsanweisung/ai_client.py:28)
- DOCX template handling and generation in [docx_generator.py](c:/Users/Max%20Nothacker/OneDrive/Desktop/Sonstiges/Programmierung/Programmieren_AH/AH_Betriebsanweisung/docx_generator.py:84)
- Dependencies in [requirements.txt](c:/Users/Max%20Nothacker/OneDrive/Desktop/Sonstiges/Programmierung/Programmieren_AH/AH_Betriebsanweisung/requirements.txt:1)

The existing zero-byte `templates/template.docx` was turned into a usable default template during the smoke test. Runtime data goes under `AH_Betriebsanweisung/data/`.

Verified with:

- Python compile check via `uv`
- End-to-end smoke test: session creation, messages, placeholder AI call, DOCX generation, DB metadata write
- Streamlit health check: `http://127.0.0.1:8501/_stcore/health` returned `200 OK`

One note: the in-app browser automation failed to attach in this Windows sandbox, so I verified through localhost health checks and Streamlit logs instead.

# AI Document Assistant Prototype

Local Streamlit prototype for AI-assisted DOCX generation.

## Run

```powershell
cd AH_Betriebsanweisung
pip install -r requirements.txt
streamlit run app.py
```

Runtime data is stored under `data/`:

- `data/assistant_sessions.sqlite3`
- `data/uploads/`
- `data/generated_docs/`

The fixed DOCX template path is `templates/template.docx`. If that file is missing or empty, the app creates a simple default template on first document generation.

## Structure

- `app.py` - Streamlit UI
- `ai_client.py` - internal AI and vision API placeholders
- `database.py` - SQLAlchemy models and persistence helpers
- `docx_generator.py` - DOCX template handling and document generation
- `storage.py` - local upload storage helpers
- `config.py` - paths and prototype settings

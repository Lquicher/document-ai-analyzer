# Academic Document Analyzer with Agentic Workflow

## 1. Project Name

**Academic Document Analyzer with Agentic Workflow and OpenAI Integration**

## 2. Objective

Build a web system that receives a PDF or image, analyzes document content with an explicit agentic backend workflow, and returns a validated structured JSON output for academic and administrative review scenarios.

The system is designed for university demonstration, with traceability (`tool_trace`), controlled error handling, and clear frontend visualization of analysis outcomes.

## 3. Architecture

The project follows a client-server architecture:

1. **Frontend (React + Vite)**
   - Upload file (PDF/image)
   - Show UI processing states (`idle`, `uploading`, `processing`, `done`, `error`)
   - Render structured JSON, summary, warnings, clarifying questions, and tool trace

2. **Backend (FastAPI + Pydantic)**
   - Receives file in `POST /analyze`
   - Executes explicit agentic orchestration
   - Uses OpenAI from server side only
   - Validates response schema before returning result

3. **OpenAI service layer**
   - Isolated in a dedicated backend service
   - Interprets extracted content (classification, summary, key field extraction)
   - Never exposes API key to frontend
   - Supports optional local fallback for demo continuity when OpenAI is unavailable

## 4. Tech Stack

### Backend
- Python 3.11+
- FastAPI
- Pydantic v2
- OpenAI Python SDK
- pypdf
- Pillow + pytesseract (for OCR on images)

### Frontend
- React 18
- Vite 6
- Fetch API (native browser)
- Component-based UI

## 5. System Flow (Agentic)

The backend orchestration (`backend/app/services/orchestrator.py`) executes:

1. Validate file type and size
2. Call `extract_document_content`
3. If extraction fails, return controlled `error`
4. Call OpenAI interpreter service for:
   - document_type
   - summary
   - extracted_data
   - warnings
   - clarification hints
5. Call `validate_document_fields`
6. Decide final status with helper `decide_final_status`
7. If needed, call `generate_clarifying_questions`
8. Validate final payload with Pydantic before API response

## 6. Tools Used in Workflow

### Tool 1: `extract_document_content`
File: `backend/app/tools/extract_document_content.py`

- Input: uploaded file bytes + filename
- Output: base text, content description, warnings, success flag

### Tool 2: `validate_document_fields`
File: `backend/app/tools/validate_document_fields.py`

- Validates required fields by document type
- Detects:
  - missing fields
  - empty fields
  - ambiguous values
  - consistency issues

### Tool 3: `generate_clarifying_questions`
File: `backend/app/tools/generate_clarifying_questions.py`

- Generates clarification questions for incomplete/ambiguous cases
- Enforces at least 2 questions when clarification is needed

### Tool Trace
Each relevant step is recorded in:

```json
{
  "tool": "string",
  "reason": "string",
  "success": true
}
```

## 7. Output Contract (first-level keys)

The API returns a Pydantic-validated payload with this first-level structure:

```json
{
  "status": "success",
  "document_type": "academic_document",
  "summary": "string",
  "extracted_data": {},
  "warnings": [],
  "needs_clarification": false,
  "clarifying_questions": [],
  "tool_trace": [
    {
      "tool": "string",
      "reason": "string",
      "success": true
    }
  ]
}
```

Allowed enums:

- `status`: `success | needs_review | error`
- `document_type`: `lab_result | academic_document | medical_document | support_document | other | unknown`

## 8. Environment Variables

### Backend (`backend/.env`)

| Variable | Required | Description |
|---|---|---|
| `APP_NAME` | No | API service name |
| `MAX_FILE_SIZE_MB` | No | Upload file size limit |
| `MAX_TEXT_CHARS` | No | Max extracted text length |
| `ENABLE_OCR` | No | Enable OCR for images |
| `CORS_ORIGINS` | No | Allowed CORS origins |
| `OPENAI_API_KEY` | Recommended | OpenAI API key (server side only) |
| `OPENAI_MODEL` | No | Model name (default `gpt-4o-mini`) |
| `OPENAI_TIMEOUT_SECONDS` | No | Timeout for OpenAI requests (default `20`) |
| `ALLOW_OPENAI_FALLBACK` | No | If `true`, local deterministic fallback runs when OpenAI fails |

### Frontend (`frontend/.env`)

| Variable | Required | Description |
|---|---|---|
| `VITE_API_URL` | No | Backend base URL (default `http://127.0.0.1:8000`) |
| `VITE_REQUEST_TIMEOUT_MS` | No | Frontend request timeout in ms (default `45000`) |

## 9. Folder Structure

```text
.
|-- backend/
|   |-- .env.example
|   |-- requirements.txt
|   `-- app/
|       |-- main.py
|       |-- schemas.py
|       |-- routes/
|       |   `-- analyze.py
|       |-- services/
|       |   |-- orchestrator.py
|       |   `-- openai_document_interpreter.py
|       `-- tools/
|           |-- extract_document_content.py
|           |-- validate_document_fields.py
|           `-- generate_clarifying_questions.py
|-- frontend/
|   |-- package.json
|   |-- vite.config.js
|   `-- src/
|       |-- App.jsx
|       |-- styles.css
|       `-- components/
|           |-- FileUploader.jsx
|           |-- ProcessingStatus.jsx
|           |-- ResultCard.jsx
|           |-- WarningList.jsx
|           |-- ClarificationPanel.jsx
|           `-- ToolTracePanel.jsx
|-- samples/
|   |-- video_case_1_clear_success.pdf
|   |-- video_case_2_ambiguous_needs_review.pdf
|   `-- video_case_3_invalid_unsupported.txt
|-- TESTING.md
`-- README.md
```

## 10. How To Run Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and set:

```env
OPENAI_API_KEY=your_real_key_here
ALLOW_OPENAI_FALLBACK=true
```

Then run:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Health check:

```powershell
curl.exe http://127.0.0.1:8000/health
```

## 11. How To Run Frontend

```powershell
cd frontend
npm install
Copy-Item ..\.env.example .env
npm run dev
```

If PowerShell blocks npm scripts:

```powershell
cmd /c npm run dev
```

Open:

- `http://localhost:5173`

## 12. Usage Examples

### API example (`POST /analyze`)

```powershell
curl.exe -X POST "http://127.0.0.1:8000/analyze" -F "file=@..\samples\video_case_1_clear_success.pdf"
```

### Frontend flow

1. Select file
2. Click analyze
3. Review:
   - processing status
   - summary
   - warnings
   - clarifying questions
   - tool trace
   - full JSON

## 13. How Output Validation Works

Validation happens in multiple layers:

1. **LLM output validation** using Pydantic schema (`LLMDocumentInterpretation`)
2. **Field-level validation** using `validate_document_fields`
3. **Final response validation** using `AnalyzeResponse.model_validate(...)`

If final validation fails, backend returns:

- `status = "error"`
- clear warnings
- traceable failure in `tool_trace`

## 14. How The System Avoids Hallucinated Data

The project avoids inventing data through:

1. Prompt constraints in OpenAI service:
   - explicitly instructs model not to invent missing values
2. Extraction and validation logic:
   - missing/ambiguous fields are tracked, not auto-filled
3. Controlled review routing:
   - ambiguous results are routed to `needs_review`
   - `needs_clarification = true`
   - clarifying questions are generated
4. Local fallback rules (when enabled):
   - extract only explicit label-based values
   - never synthesize absent values

## 15. Video Demo: 3 Required Cases

Use the prepared files:

1. **Clear case**  
   File: `samples/video_case_1_clear_success.pdf`  
   Expected: `status = "success"`

2. **Ambiguous/incomplete case**  
   File: `samples/video_case_2_ambiguous_needs_review.pdf`  
   Expected:
   - `status = "needs_review"`
   - `needs_clarification = true`
   - at least 2 questions in `clarifying_questions`

3. **Controlled error case**  
   File: `samples/video_case_3_invalid_unsupported.txt`  
   Expected: `status = "error"`

For exact recording script (< 3 minutes), see:

- `TESTING.md`

## 16. Academic Notes

This deliverable is designed to demonstrate:

- separation of concerns (routes, services, tools)
- explicit agentic workflow orchestration
- model integration with server-side security
- strict structured output validation
- traceability for explainability and auditability

# Testing Guide (Video Demo)

This guide prepares a 3-case demo using files in `samples/`.

## Prerequisites

1. Backend running (`backend/.env` configured).
2. Recommended: valid OpenAI key in `backend/.env`:
   - `OPENAI_API_KEY=...`
3. If no key is available, keep fallback enabled:
   - `ALLOW_OPENAI_FALLBACK=true`
4. Frontend running at `http://localhost:5173`.
5. Backend running at `http://127.0.0.1:8000`.

## Files To Use

Use exactly these files:

1. `samples/video_case_1_clear_success.pdf`
2. `samples/video_case_2_ambiguous_needs_review.pdf`
3. `samples/video_case_3_invalid_unsupported.txt`

## Expected Result Per Case

### Case 1: Clear document

- Upload: `samples/video_case_1_clear_success.pdf`
- Expected:
  - `status = "success"`
  - `document_type = "academic_document"` (or consistent academic classification)
  - `summary` populated
  - `warnings` empty or minimal
  - `tool_trace` visible with successful steps

### Case 2: Ambiguous / incomplete document

- Upload: `samples/video_case_2_ambiguous_needs_review.pdf`
- Expected:
  - `status = "needs_review"`
  - `needs_clarification = true`
  - `clarifying_questions` has at least 2 items
  - warnings and/or validation notes visible
  - `tool_trace` shows validation and clarification generation

### Case 3: Controlled error (unsupported file)

- Upload: `samples/video_case_3_invalid_unsupported.txt`
- Expected:
  - `status = "error"`
  - controlled warning/summary explaining unsupported file type
  - `tool_trace` includes file validation failure

## Quick Run Commands

### Backend

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend

```powershell
cd frontend
npm run dev
```

If PowerShell blocks npm scripts:

```powershell
cd frontend
cmd /c npm run dev
```

## 3-Minute Video Script

### 0:00 - 0:25 (Setup)

1. Show backend terminal running (`/health` available).
2. Show frontend in browser.
3. Mention: "This demo covers success, needs_review, and controlled error."

### 0:25 - 1:10 (Case 1: success)

1. Upload `video_case_1_clear_success.pdf`.
2. Click analyze.
3. Show:
   - status panel -> `done`
   - response `status = success`
   - summary
   - tool trace entries

### 1:10 - 2:00 (Case 2: needs_review)

1. Upload `video_case_2_ambiguous_needs_review.pdf`.
2. Click analyze.
3. Show:
   - response `status = needs_review`
   - `needs_clarification = true`
   - at least 2 `clarifying_questions`
   - warnings section

### 2:00 - 2:40 (Case 3: error)

1. Upload `video_case_3_invalid_unsupported.txt`.
2. Click analyze.
3. Show:
   - response `status = error`
   - controlled message in warnings/summary
   - trace entry for failed file validation

### 2:40 - 3:00 (Close)

1. Scroll to JSON panel quickly.
2. Highlight contract fields:
   - `status`
   - `summary`
   - `warnings`
   - `clarifying_questions`
   - `tool_trace`
3. End with: "The workflow is traceable and handles success, review, and error paths."

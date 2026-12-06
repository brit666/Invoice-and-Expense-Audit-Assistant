# Phase 1 - Upload, extraction, jobs (Sonnet)
Read: `docs/CONTRACT.md` only. Prior phase code exists; read only files you edit.

Build:
1. `services/jobs.py`: `create_job(db,type,input_ref)`, and `run(job_id, fn)` used with BackgroundTasks (own DB session; sets running/succeeded/failed + bounded `error_code`, never leaves a job stuck). `routers/jobs.py`: GET /jobs/{id} (tenant-checked).
2. `routers/uploads.py`: POST /uploads (type by content signature not filename, 10 MB cap -> 413, generated filename under /data/uploads, sha256, create invoice) and GET /uploads/{id}/preview (png, auth'd, tenant-checked).
3. `services/ocr.py`: text + word boxes from PDF/image, writes `preview.png`, computes phash from preview. Normalize boxes to 0-1.
4. `services/extract.py`: rules/regex per CONTRACT Extraction -> fields JSON + vendor/invoice_no/total/issued_on columns. `services/gemini.py`: optional fill of missing fields only, pydantic-validated, values must appear in raw_text, `GEMINI_MODEL` from env, timeout 20s, failures swallowed.
5. `routers/invoices.py`: POST /p03/invoice-extractions (202 + job), GET and PATCH /p03/invoices/{id} (expected_version -> 409; employee may only access own invoices; reviewers/approvers all).

Done when: with curl, upload a sample invoice PDF and PNG, run extraction, poll the job to `succeeded`, GET invoice shows fields with bboxes; PATCH works; a bad file type returns 422.
Don't: claims, dupes, frontend, tests.

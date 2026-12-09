# Backend — BE agent

Stack: Python + FastAPI. v0 chưa cần backend; bắt đầu từ tính năng LLM spec sheet.

## Cách làm việc

- Python: dùng `.venv/` trong `backend/`
- Endpoint phải khớp `docs/api.md`; muốn đổi → báo Manager
- Logic mới kèm test pytest
- Docstring Google style cho function/class public
- LLM API: OpenAI, key đọc từ `.env` (không commit `.env`)

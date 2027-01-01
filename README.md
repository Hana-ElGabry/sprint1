# Tareeq Field Services — Expense Assistant

A small Streamlit chat app that extracts structured expenses from Arabic/English technician messages and receipt photos using **Pydantic AI** + **Gemini**, saves confirmed entries to **SQLite**, and surfaces errors clearly instead of failing silently.

## Features
- **Chat with image upload:** Send text (e.g., `"دفعت 120 بنزين"`), multiple expenses in one message, or a receipt photo with no text.
- **No guessing:** If an amount is missing or unreadable, the model sets `needs_clarification=True` and asks the technician before saving.
- **Visible failure handling:** Automatic retries for transient HTTP errors (`429`, `502`, `503`, `504`) via `AsyncHTTPX2TenacityTransport`. Any failure displays a clear error stating nothing was saved.
- **Saved Expenses page:** View all recorded expenses in SQLite, see the EGP total, and export as CSV.
- **Optional Langfuse tracing:** Automatically enabled when `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY` are set in `.env`.

## How to Run

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
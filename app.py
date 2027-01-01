import asyncio
import pandas as pd
import streamlit as st

from config import validate_config
from llm import extract_expenses
from storage import init_db, load_expenses, save_expenses

st.set_page_config(page_title="Tareeq Expense Assistant", layout="centered")

# Startup checks
try:
    validate_config()
    init_db()
except Exception as err:
    st.error(f"Startup configuration error: {err}")
    st.stop()

page = st.sidebar.radio("Navigation", ["💬 Submit Expense", "📋 Saved Expenses"])
technician = st.sidebar.text_input("Technician Name", value="Anonymous")

# -----------------------------------
# Page 1: Chat Interface
# -----------------------------------
if page == "💬 Submit Expense":
    st.title("Tareeq Field Services — Expense Chat")
    st.caption("Send an expense message (Arabic or English), attach a receipt photo, or both.")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input(
        "e.g. دفعت 120 بنزين or attach a receipt...",
        accept_file=True,
        file_type=["png", "jpg", "jpeg", "webp"],
    )

    if user_input:
        text = user_input.text or ""
        uploaded_file = user_input.files[0] if user_input.files else None

        display_text = text if text else "📎 Attached a receipt image."
        if text and uploaded_file:
            display_text = f"{text}\n\n📎 *{uploaded_file.name}*"

        st.session_state.messages.append({"role": "user", "content": display_text})
        with st.chat_message("user"):
            st.markdown(display_text)
            if uploaded_file:
                st.image(uploaded_file, width=250)

        with st.chat_message("assistant"):
            with st.spinner("Processing expense..."):
                try:
                    image_bytes = uploaded_file.getvalue() if uploaded_file else None
                    media_type = uploaded_file.type if uploaded_file else None

                    extraction = asyncio.run(
                        extract_expenses(
                            message=text,
                            image_bytes=image_bytes,
                            image_media_type=media_type,
                        )
                    )

                    if extraction.needs_clarification or not extraction.expenses:
                        reply = f"⚠️ **Not saved yet.** {extraction.assistant_reply}"
                        st.warning(reply)
                    else:
                        saved_count = save_expenses(
                            technician=technician.strip() or "Anonymous",
                            items=extraction.expenses,
                            raw_message=text or f"[Image: {uploaded_file.name}]",
                        )
                        summary_lines = [
                            f"- **{e.category}** — {e.amount} {e.currency} ({e.description})"
                            for e in extraction.expenses
                            if e.amount is not None
                        ]
                        reply = (
                            f"✅ **Saved {saved_count} expense(s):**\n"
                            + "\n".join(summary_lines)
                            + f"\n\n{extraction.assistant_reply}"
                        )
                        st.success(reply)

                    st.session_state.messages.append({"role": "assistant", "content": reply})

                except Exception as err:
                    error_msg = (
                        "❌ **Could not process your expense and nothing was saved.**\n\n"
                        f"Reason: `{type(err).__name__}: {err}`\n\n"
                        "Please try again or resend the receipt clearly."
                    )
                    st.error(error_msg)
                    st.session_state.messages.append({"role": "assistant", "content": error_msg})

# -----------------------------------
# Page 2: Saved Expenses Viewer
# -----------------------------------
else:
    st.title("Saved Expenses")
    rows = load_expenses()

    if not rows:
        st.info("No expenses saved yet.")
    else:
        df = pd.DataFrame(rows)
        total_egp = df.loc[df["currency"] == "EGP", "amount"].sum()
        st.metric("Total Saved (EGP)", f"{total_egp:,.2f}")
        st.dataframe(df, use_container_width=True, hide_index=True)

        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Download CSV",
            data=csv,
            file_name="tareeq_expenses.csv",
            mime="text/csv",
        )
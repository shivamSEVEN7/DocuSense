import html

import streamlit as st

from docusense.pipeline import process_document
from docusense.question_answering import answer_question
from docusense.summarizer import get_summary
from docusense.database.repositories.chunk_repository import get_document_chunks
from docusense.database.repositories.document_repository import (
    get_document_summary,
    list_documents,
)


st.set_page_config(
    page_title="DocuSense",
    page_icon="📄",
    layout="wide"
)

# ---------- Styling ----------
st.markdown(
    """
    <style>
    footer {visibility: hidden;}
    .block-container {padding-top: 2rem; max-width: 1100px;}

    /* Sidebar: minimal tweaks only */
    section[data-testid="stSidebar"] .stButton > button {
        text-align: left;
        white-space: normal;
        word-break: break-word;
    }
    section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
        background: transparent;
        border: 1px solid rgba(128,128,128,.15);
    }
    section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
        background: rgba(108,99,255,.08);
        border-color: rgba(108,99,255,.3);
    }
    .sidebar-brand-text {
        font-size: 1.3rem; font-weight: 700;
        background: linear-gradient(90deg, #6C63FF, #00C2A8);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }
    .sidebar-tagline {font-size: 0.8rem; color: rgba(128,128,128,.7); margin-bottom: 0.5rem;}
    .sidebar-divider {margin: 0.5rem 0; border-color: rgba(128,128,128,.15);}
    .sidebar-section-title {font-size: 0.7rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: rgba(128,128,128,.6); margin-bottom: 0.4rem;}
    .doc-meta {font-size: 0.75rem; color: rgba(128,128,128,.7); margin-top: 0.15rem;}
    .active-doc-indicator {border-left: 3px solid #6C63FF; padding-left: 0.5rem;}

    .brand-name {
        font-size: 1.6rem; font-weight: 800;
        background: linear-gradient(90deg, #6C63FF, #00C2A8);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }

    .hero {
        padding: 2.2rem 1.8rem; border-radius: 18px; margin-bottom: 1.2rem;
        background: linear-gradient(135deg, rgba(108,99,255,.16), rgba(0,194,168,.14));
        border: 1px solid rgba(128,128,128,.22);
    }
    .hero h1 {margin: 0 0 .4rem 0; font-size: 2rem;}
    .hero p {margin: 0; opacity: .85; font-size: 1.02rem;}

    .step-card {
        border: 1px solid rgba(128,128,128,.25); border-radius: 14px;
        padding: 1rem 1.1rem; height: 100%;
    }
    .step-card b {font-size: 1.02rem;}
    .step-card span {opacity: .8; font-size: .92rem;}

    .doc-header {
        padding: 1.1rem 1.3rem; border-radius: 16px; margin-bottom: .8rem;
        background: linear-gradient(135deg, rgba(108,99,255,.12), rgba(0,194,168,.08));
        border: 1px solid rgba(128,128,128,.22);
    }
    .doc-title {font-size: 1.35rem; font-weight: 700; word-break: break-word;}

    .chip {
        display: inline-block; padding: 2px 11px; margin: 8px 6px 0 0;
        border-radius: 999px; font-size: .78rem;
        background: rgba(108,99,255,.14); border: 1px solid rgba(108,99,255,.35);
    }

    .upload-zone {
        border: 2px dashed rgba(108,99,255,.4);
        border-radius: 16px;
        padding: 3rem 2rem;
        text-align: center;
        background: rgba(108,99,255,.04);
        transition: all 0.2s ease;
    }
    .upload-zone:hover {
        border-color: #6C63FF;
        background: rgba(108,99,255,.08);
    }
    .upload-icon {font-size: 3rem; margin-bottom: 1rem;}
    .upload-title {font-size: 1.5rem; font-weight: 700; margin-bottom: 0.5rem;}
    .upload-subtitle {opacity: .7; font-size: 1rem;}
    </style>
    """,
    unsafe_allow_html=True,
)

FILE_ICONS = {"pdf": "📕", "docx": "📘", "txt": "📄"}

st.session_state.setdefault("uploader_key", 0)
st.session_state.setdefault("chats", {})
st.session_state.setdefault("active_doc", None)

if "flash" in st.session_state:
    st.toast(st.session_state.pop("flash"), icon="✅")


# ---------- Helpers ----------
def human_size(num_bytes):
    if not num_bytes:
        return "-"
    size = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024


def run_summary(doc_id, force):
    with st.spinner("Reading the document and writing a summary..."):
        result = get_summary(doc_id, force=force)
    st.session_state[f"summary_{doc_id}"] = {
        "summary": result["summary"],
        "used": result["chunks_used"],
        "total": result["chunks_total"],
    }


def show_sources(sources):
    if not sources:
        return
    with st.expander(f"📚 Sources ({len(sources)})"):
        for s in sources:
            page = s["page"] if s["page"] is not None else "-"
            st.markdown(f"**Page {page} · Chunk {s['chunk_index']}**")
            st.progress(
                max(0.0, min(1.0, s["similarity"])),
                text=f"Relevance {s['similarity']:.0%}"
            )
            st.caption(s["content"])


# ---------- Sidebar: Brand + Document History ----------
with st.sidebar:
    # Brand at very top
    st.markdown(
        '<span class="sidebar-brand-text">DocuSense</span>',
        unsafe_allow_html=True
    )
    st.markdown('<div class="sidebar-tagline">AI-powered document analyzer</div>', unsafe_allow_html=True)
    st.markdown('<hr class="sidebar-divider">', unsafe_allow_html=True)

    # Upload New Document Button
    st.markdown('<div class="sidebar-section-title">Actions</div>', unsafe_allow_html=True)
    if st.button("Upload New Document", type="primary", use_container_width=True):
        st.session_state["active_doc"] = None
        st.rerun()

    st.markdown('<hr class="sidebar-divider">', unsafe_allow_html=True)

    documents = list_documents()
    doc_map = {d[0]: d for d in documents}

    # Clear selection if document no longer exists
    if st.session_state.get("active_doc") not in doc_map:
        st.session_state.pop("active_doc", None)

    st.markdown('<div class="sidebar-section-title">Your Documents</div>', unsafe_allow_html=True)

    if documents:
        for did, (_, filename, file_type, page_count, file_size, created_at) in doc_map.items():
            is_active = st.session_state.get("active_doc") == did

            meta_parts = []
            if page_count:
                meta_parts.append(f"{page_count} pages")
            meta_parts.append(human_size(file_size))
            if created_at:
                meta_parts.append(f"{created_at:%d %b %Y}")
            meta = " • ".join(meta_parts)

            # Simple button with metadata below
            btn_type = "primary" if is_active else "secondary"
            if st.button(filename, key=f"doc_select_{did}", use_container_width=True, type=btn_type):
                st.session_state["active_doc"] = did
                st.rerun()

            st.markdown(f'<div class="doc-meta">{meta}</div>', unsafe_allow_html=True)
    else:
        st.markdown(
            '<div style="text-align: center; padding: 1.5rem; color: rgba(128,128,128,.6);">'
            'No documents yet.<br>Click <b>Upload New Document</b> above to start.'
            '</div>',
            unsafe_allow_html=True
        )


# ---------- Main Area ----------
active_id = st.session_state.get("active_doc")

if active_id is None:
    # ----- Upload Landing Page -----
    st.markdown(
        """
        <div class="hero">
            <h1>Understand any document in seconds</h1>
            <p>Upload a PDF, Word or text file, get a clear summary, and ask
            questions answered straight from its content, with sources.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

    steps = [
        ("1 · Upload", "Add a PDF, DOCX or TXT file below."),
        ("2 · Summarize", "Get an overview and key points in one click."),
        ("3 · Ask", "Chat with the document and see the exact sources."),
    ]

    for col, (title, text) in zip(st.columns(3), steps):
        col.markdown(
            f"<div class='step-card'><b>{title}</b><br><span>{text}</span></div>",
            unsafe_allow_html=True
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # Centered upload zone
    col_left, col_center, col_right = st.columns([1, 2, 1])
    with col_center:
        st.markdown(
            """
            <div class="upload-zone">
                <div class="upload-icon">📄</div>
                <div class="upload-title">Drop your document here</div>
                <div class="upload-subtitle">PDF, DOCX, or TXT · Max 200MB</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        uploaded_file = st.file_uploader(
            "Upload a document",
            type=["pdf", "docx", "txt"],
            label_visibility="collapsed",
            key=f"uploader_{st.session_state['uploader_key']}"
        )

        if uploaded_file:
            if st.button("⚡ Process document", type="primary", use_container_width=True):
                progress = st.progress(0, text="Reading document...")

                def on_progress(done, total):
                    progress.progress(
                        done / total,
                        text=f"Embedding chunks {done}/{total}"
                    )

                try:
                    result = process_document(
                        uploaded_file.name,
                        uploaded_file.getvalue(),
                        on_progress=on_progress
                    )
                    st.session_state["active_doc"] = result["document_id"]
                    st.session_state["uploader_key"] += 1
                    st.session_state["flash"] = (
                        f"Processed {uploaded_file.name} ({result['chunk_count']} chunks)"
                    )
                    st.rerun()

                except Exception as e:
                    progress.empty()
                    st.error(f"Document processing failed: {e}")

else:
    # ----- Document View -----
    _, filename, file_type, page_count, file_size, created_at = doc_map[active_id]

    chips = [
        (file_type or "").upper(),
        f"{page_count} pages" if page_count else None,
        human_size(file_size),
        f"Uploaded {created_at:%d %b %Y}" if created_at else None,
    ]
    chips_html = "".join(
        f"<span class='chip'>{html.escape(c)}</span>" for c in chips if c
    )

    st.markdown(
        f"""
        <div class="doc-header">
            <div class="doc-title">{FILE_ICONS.get(file_type, '📄')} {html.escape(filename)}</div>
            <div>{chips_html}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    view = st.radio(
        "View",
        ["📝 Summary", "💬 Ask", "🔍 Details"],
        horizontal=True,
        label_visibility="collapsed",
        key="view"
    )

    # ---------- Summary ----------
    if view == "📝 Summary":

        summary_key = f"summary_{active_id}"

        if summary_key not in st.session_state:
            saved = get_document_summary(active_id)
            st.session_state[summary_key] = (
                {"summary": saved, "used": None, "total": None} if saved else None
            )

        state = st.session_state[summary_key]

        if state is None:
            with st.container(border=True):
                st.markdown("### ✨ No summary yet")
                st.write(
                    "Generate an overview with key points and important details. "
                    "It is saved, so you only do this once."
                )
                generate = st.button("Generate summary", type="primary")

            if generate:
                failed = False
                try:
                    run_summary(active_id, force=False)
                except Exception as e:
                    failed = True
                    st.error(f"Could not summarize: {e}")
                if not failed:
                    st.rerun()

        else:
            header_cols = st.columns([5, 1.4, 1.4])
            header_cols[0].markdown("### Summary")

            header_cols[1].download_button(
                "⬇ Download",
                data=state["summary"],
                file_name=f"{filename.rsplit('.', 1)[0]}_summary.md",
                mime="text/markdown",
                use_container_width=True
            )

            if header_cols[2].button("🔄 Regenerate", use_container_width=True):
                try:
                    run_summary(active_id, force=True)
                    state = st.session_state[summary_key]
                except Exception as e:
                    st.error(f"Could not regenerate: {e}")

            with st.container(border=True):
                st.markdown(state["summary"])

            if state["used"] and state["total"] and state["used"] < state["total"]:
                st.caption(
                    f"Summarized from {state['used']} key sections out of {state['total']}."
                )
            else:
                st.caption("Saved summary. Use Regenerate to create a fresh one.")

    # ---------- Ask ----------
    elif view == "💬 Ask":

        chat = st.session_state["chats"].setdefault(active_id, [])

        top = st.columns([6, 1.4])
        top[0].markdown("### Ask this document")
        if chat and top[1].button("🧹 Clear chat", use_container_width=True):
            st.session_state["chats"][active_id] = []
            st.rerun()

        if not chat:
            st.info(
                "Ask a specific question, for example about a number, a rule or a date. "
                "Answers come only from this document."
            )

        for message in chat:
            with st.chat_message(
                message["role"],
                avatar="🧑" if message["role"] == "user" else "📄"
            ):
                st.markdown(message["content"])
                if message["role"] == "assistant":
                    show_sources(message.get("sources"))

        question = st.chat_input("Ask anything about this document...")

        if question:
            chat.append({"role": "user", "content": question})

            with st.chat_message("user", avatar="🧑"):
                st.markdown(question)

            with st.chat_message("assistant", avatar="📄"):
                try:
                    with st.spinner("Searching the document..."):
                        result = answer_question(active_id, question)

                    st.markdown(result["answer"])
                    show_sources(result["sources"])

                    chat.append({
                        "role": "assistant",
                        "content": result["answer"],
                        "sources": result["sources"],
                    })

                except Exception as e:
                    st.error(f"Could not answer: {e}")

    # ---------- Details ----------
    else:

        rows = get_document_chunks(active_id)

        st.markdown("### Document details")

        metrics = st.columns(4)
        metrics[0].metric("Pages", page_count if page_count else "-")
        metrics[1].metric("Chunks", len(rows))
        metrics[2].metric("Type", (file_type or "-").upper())
        metrics[3].metric("Size", human_size(file_size))

        with st.expander("Stored chunks"):
            for row in rows[:50]:
                page = row[4] if row[4] is not None else "-"
                st.markdown(f"**Chunk {row[2]} · Page {page}**")
                st.caption(row[3])
            if len(rows) > 50:
                st.caption(f"Showing the first 50 of {len(rows)} chunks.")
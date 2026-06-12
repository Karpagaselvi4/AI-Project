import streamlit as st
import PyPDF2
import google.generativeai as genai
import io

st.set_page_config(
    page_title="PDF Chat",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    /* Global */
    [data-testid="stAppViewContainer"] {
        background: #0f1117;
    }
    [data-testid="stSidebar"] {
        background: #161b22;
        border-right: 1px solid #30363d;
    }
    [data-testid="stSidebar"] * {
        color: #c9d1d9;
    }

    /* Hide default header */
    [data-testid="stHeader"] { background: transparent; }

    /* Hero */
    .hero {
        text-align: center;
        padding: 3rem 1rem 1.5rem;
    }
    .hero h1 {
        font-size: 2.6rem;
        font-weight: 800;
        background: linear-gradient(135deg, #6e40c9, #2f81f7, #3fb950);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.4rem;
    }
    .hero p {
        color: #8b949e;
        font-size: 1.05rem;
    }

    /* Upload card */
    .upload-card {
        background: #161b22;
        border: 2px dashed #30363d;
        border-radius: 16px;
        padding: 2rem;
        text-align: center;
        margin: 1.5rem auto;
        max-width: 560px;
        transition: border-color 0.2s;
    }
    .upload-card:hover { border-color: #2f81f7; }

    /* PDF badge */
    .pdf-badge {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        background: #1f2937;
        border: 1px solid #3fb950;
        border-radius: 999px;
        padding: 6px 16px;
        color: #3fb950;
        font-size: 0.85rem;
        font-weight: 600;
        margin-bottom: 1.2rem;
    }

    /* Chat container */
    .chat-wrapper {
        max-width: 760px;
        margin: 0 auto;
        padding-bottom: 6rem;
    }

    /* Chat bubbles */
    .bubble-user {
        display: flex;
        justify-content: flex-end;
        margin: 0.75rem 0;
    }
    .bubble-user .msg {
        background: #2f81f7;
        color: #fff;
        border-radius: 18px 18px 4px 18px;
        padding: 12px 18px;
        max-width: 72%;
        font-size: 0.95rem;
        line-height: 1.5;
    }
    .bubble-ai {
        display: flex;
        align-items: flex-start;
        gap: 10px;
        margin: 0.75rem 0;
    }
    .bubble-ai .avatar {
        width: 34px; height: 34px;
        border-radius: 50%;
        background: linear-gradient(135deg, #6e40c9, #2f81f7);
        display: flex; align-items: center; justify-content: center;
        font-size: 1rem;
        flex-shrink: 0;
        margin-top: 2px;
    }
    .bubble-ai .msg {
        background: #161b22;
        border: 1px solid #30363d;
        color: #c9d1d9;
        border-radius: 4px 18px 18px 18px;
        padding: 12px 18px;
        max-width: 82%;
        font-size: 0.95rem;
        line-height: 1.6;
    }

    /* Thinking animation */
    .thinking {
        display: flex;
        gap: 5px;
        padding: 10px 0 4px 44px;
    }
    .thinking span {
        width: 8px; height: 8px;
        border-radius: 50%;
        background: #2f81f7;
        animation: bounce 1.2s infinite ease-in-out;
    }
    .thinking span:nth-child(2) { animation-delay: 0.2s; }
    .thinking span:nth-child(3) { animation-delay: 0.4s; }
    @keyframes bounce {
        0%, 80%, 100% { transform: translateY(0); opacity: 0.4; }
        40%            { transform: translateY(-6px); opacity: 1; }
    }

    /* Input bar */
    .stChatInput > div {
        background: #161b22 !important;
        border: 1px solid #30363d !important;
        border-radius: 12px !important;
    }
    .stChatInput textarea {
        color: #c9d1d9 !important;
    }

    /* Sidebar branding */
    .sidebar-brand {
        font-size: 1.25rem;
        font-weight: 700;
        color: #c9d1d9;
        margin-bottom: 0.2rem;
    }
    .sidebar-sub {
        font-size: 0.78rem;
        color: #8b949e;
        margin-bottom: 1.5rem;
    }

    /* Steps */
    .step {
        display: flex;
        align-items: center;
        gap: 10px;
        background: #0d1117;
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 8px;
        font-size: 0.83rem;
        color: #8b949e;
    }
    .step-num {
        width: 22px; height: 22px;
        border-radius: 50%;
        background: #21262d;
        border: 1px solid #30363d;
        display: flex; align-items: center; justify-content: center;
        font-size: 0.72rem;
        font-weight: 700;
        color: #c9d1d9;
        flex-shrink: 0;
    }

    /* Scrollbar */
    ::-webkit-scrollbar { width: 6px; }
    ::-webkit-scrollbar-track { background: #0f1117; }
    ::-webkit-scrollbar-thumb { background: #30363d; border-radius: 4px; }

    /* Streamlit elements cleanup */
    .stTextInput > label, .stFileUploader > label { color: #8b949e !important; }
    .stAlert { border-radius: 10px !important; }
    div[data-testid="stFileUploader"] { background: transparent; }
    div[data-testid="stFileUploader"] section { border: none; background: transparent; }
</style>
""", unsafe_allow_html=True)

# ── Session state ──────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "pdf_text" not in st.session_state:
    st.session_state.pdf_text = ""
if "pdf_name" not in st.session_state:
    st.session_state.pdf_name = ""
if "pdf_pages" not in st.session_state:
    st.session_state.pdf_pages = 0

# ── Sidebar ────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="sidebar-brand">📄 PDF Chat</div>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-sub">Powered by Google Gemini</div>', unsafe_allow_html=True)

    api_key = st.text_input("Gemini API Key", type="password", placeholder="AIza...")
    st.caption("Get your key at [aistudio.google.com](https://aistudio.google.com/app/apikey)")

    st.divider()
    st.markdown("**How to use**")
    for num, text in [("1", "Enter your API key"), ("2", "Upload a PDF"), ("3", "Ask anything")]:
        st.markdown(f'<div class="step"><div class="step-num">{num}</div>{text}</div>', unsafe_allow_html=True)

    st.divider()
    if st.session_state.pdf_name:
        st.markdown(f"**Loaded:** `{st.session_state.pdf_name}`")
        st.caption(f"{st.session_state.pdf_pages} page(s) · {len(st.session_state.pdf_text):,} chars")
        if st.button("Clear PDF & Chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state.pdf_text = ""
            st.session_state.pdf_name = ""
            st.session_state.pdf_pages = 0
            st.rerun()

# ── Hero ───────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <h1>Chat with your PDF</h1>
    <p>Upload a document and ask anything — powered by Gemini AI</p>
</div>
""", unsafe_allow_html=True)

# ── PDF Upload ─────────────────────────────────────────────────
if not st.session_state.pdf_text:
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        uploaded_file = st.file_uploader(
            "Drop your PDF here",
            type="pdf",
            label_visibility="collapsed",
        )
        if uploaded_file:
            if not api_key:
                st.warning("Please enter your Gemini API key in the sidebar first.")
            else:
                with st.spinner("Extracting text from PDF..."):
                    reader = PyPDF2.PdfReader(io.BytesIO(uploaded_file.read()))
                    text = "\n".join(page.extract_text() or "" for page in reader.pages)
                    st.session_state.pdf_text = text
                    st.session_state.pdf_name = uploaded_file.name
                    st.session_state.pdf_pages = len(reader.pages)
                st.rerun()
else:
    # ── PDF loaded badge ───────────────────────────────────────
    bcol1, bcol2, bcol3 = st.columns([1, 2, 1])
    with bcol2:
        st.markdown(
            f'<div style="text-align:center"><span class="pdf-badge">📄 {st.session_state.pdf_name} &nbsp;·&nbsp; {st.session_state.pdf_pages} pages</span></div>',
            unsafe_allow_html=True,
        )

    # ── Chat history ───────────────────────────────────────────
    st.markdown('<div class="chat-wrapper">', unsafe_allow_html=True)
    if not st.session_state.messages:
        st.markdown("""
        <div style="text-align:center; color:#8b949e; padding: 2rem 0 1rem;">
            <div style="font-size:2.5rem; margin-bottom:0.5rem;">💬</div>
            <div>Ask a question or try <strong style="color:#c9d1d9;">"summarise this pdf"</strong></div>
        </div>
        """, unsafe_allow_html=True)

    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(f'<div class="bubble-user"><div class="msg">{msg["content"]}</div></div>', unsafe_allow_html=True)
        else:
            st.markdown(
                f'<div class="bubble-ai"><div class="avatar">✦</div><div class="msg">{msg["content"]}</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown('</div>', unsafe_allow_html=True)

    # ── Chat input ─────────────────────────────────────────────
    question = st.chat_input("Ask anything about your PDF…")
    if question:
        if not api_key:
            st.warning("Enter your Gemini API key in the sidebar.")
        else:
            st.session_state.messages.append({"role": "user", "content": question})

            if "summarise" in question.lower() or "summarize" in question.lower():
                prompt = f"Summarise the following document in a clear, structured way with key points:\n\n{st.session_state.pdf_text}"
            else:
                prompt = (
                    f"Answer the question based only on the document below. "
                    f"Be concise and helpful.\n\nDocument:\n{st.session_state.pdf_text}\n\nQuestion: {question}"
                )

            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-1.5-flash")

            with st.spinner(""):
                response = model.generate_content(prompt)
                answer = response.text

            st.session_state.messages.append({"role": "assistant", "content": answer})
            st.rerun()

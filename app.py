import streamlit as st
import base64
import difflib
import re
import io

import PyPDF2
import docx
import spacy
from sklearn.feature_extraction.text import TfidfVectorizer

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Resume Optimization Tool",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Load spaCy model ──────────────────────────────────────────────────────────
@st.cache_resource
def load_nlp():
    try:
        return spacy.load("en_core_web_sm")
    except OSError:
        import subprocess
        subprocess.run(["python", "-m", "spacy", "download", "en_core_web_sm"], check=True)
        return spacy.load("en_core_web_sm")

nlp = load_nlp()

# ── Text Extraction ───────────────────────────────────────────────────────────
def extract_text_from_pdf(file) -> str:
    reader = PyPDF2.PdfReader(file)
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
    return text


def extract_text_from_docx(file) -> str:
    doc = docx.Document(file)
    return "\n".join([para.text for para in doc.paragraphs])


def extract_text(file) -> str:
    name = file.name.lower()
    if name.endswith(".pdf"):
        return extract_text_from_pdf(file)
    elif name.endswith(".docx"):
        return extract_text_from_docx(file)
    return file.read().decode("utf-8", errors="ignore")


# ── Text Preprocessing ────────────────────────────────────────────────────────
def clean_text(text: str) -> str:
    text = re.sub(r"http\S+|www\S+", "", text)
    text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.lower().strip()


# ── Keyword Analysis (TF-IDF) ─────────────────────────────────────────────────
def extract_keywords_tfidf(text: str, top_n: int = 10) -> list[str]:
    sentences = [s.strip() for s in text.split(".") if s.strip()]
    if not sentences or len(sentences) < 2:
        words = text.split()
        return list(dict.fromkeys(words))[:top_n]
    try:
        vectorizer = TfidfVectorizer(stop_words="english", max_features=50)
        vectorizer.fit_transform(sentences)
        feature_names = vectorizer.get_feature_names_out()
        return list(feature_names[:top_n])
    except Exception:
        return []


# ── NLP Entity Extraction ─────────────────────────────────────────────────────
def extract_entities(text: str) -> dict:
    doc = nlp(text[:100000])  # spaCy limit guard
    entities: dict[str, list[str]] = {}
    for ent in doc.ents:
        entities.setdefault(ent.label_, [])
        if ent.text.strip() not in entities[ent.label_]:
            entities[ent.label_].append(ent.text.strip())
    return entities


# ── Resume Structure Evaluation ───────────────────────────────────────────────
SECTIONS = ["experience", "education", "skills", "projects", "summary", "certifications"]

def analyze_resume_structure(text: str) -> list[str]:
    lower = text.lower()
    return [s for s in SECTIONS if s not in lower]


# ── Quantifiable Achievements Check ──────────────────────────────────────────
ACTION_VERBS = [
    "developed", "led", "managed", "designed", "implemented", "created",
    "achieved", "improved", "increased", "reduced", "built", "launched",
    "delivered", "optimized", "coordinated", "executed", "established",
    "spearheaded", "streamlined", "mentored",
]

METRIC_PATTERN = re.compile(r"\d+%?|\$[\d,]+|[\d,]+ (users|customers|projects|teams|people)")


def check_quantifiable_achievements(text: str) -> list[str]:
    weak = []
    for sentence in text.split("."):
        s = sentence.strip().lower()
        has_verb = any(v in s for v in ACTION_VERBS)
        has_metric = bool(METRIC_PATTERN.search(s))
        if has_verb and not has_metric and len(s) > 20:
            weak.append(sentence.strip())
    return weak[:5]  # return at most 5


# ── Suggestions Generator ─────────────────────────────────────────────────────
def suggest_improvements(resume_text: str, job_desc: str) -> dict:
    resume_clean = clean_text(resume_text)
    job_clean = clean_text(job_desc)

    resume_keywords = set(extract_keywords_tfidf(resume_clean, top_n=20))
    job_keywords = set(extract_keywords_tfidf(job_clean, top_n=20))
    missing_keywords = job_keywords - resume_keywords

    action_verb_count = sum(1 for v in ACTION_VERBS if v in resume_clean)
    missing_sections = analyze_resume_structure(resume_text)
    weak_sentences = check_quantifiable_achievements(resume_text)

    suggestions: dict[str, list[str]] = {
        "Keywords": [],
        "Action Verbs": [],
        "Quantifiable Achievements": [],
        "Resume Structure": [],
    }

    if missing_keywords:
        suggestions["Keywords"].append(
            f"Add missing keywords from the job description: **{', '.join(sorted(missing_keywords)[:10])}**"
        )
    else:
        suggestions["Keywords"].append("✅ Your resume covers the key job-description keywords.")

    if action_verb_count < 3:
        suggestions["Action Verbs"].append(
            f"Use more action verbs (only {action_verb_count} found). "
            f"Try: *developed, optimized, implemented, spearheaded, delivered*."
        )
    else:
        suggestions["Action Verbs"].append(
            f"✅ Good use of action verbs ({action_verb_count} detected)."
        )

    if weak_sentences:
        for ws in weak_sentences:
            suggestions["Quantifiable Achievements"].append(
                f"Strengthen: *\"{ws[:80]}...\"* — add a metric like percentages, numbers, or dollar amounts."
            )
    else:
        suggestions["Quantifiable Achievements"].append(
            "✅ Your resume includes measurable achievements."
        )

    if missing_sections:
        suggestions["Resume Structure"].append(
            f"Add missing sections: **{', '.join(s.capitalize() for s in missing_sections)}**"
        )
    else:
        suggestions["Resume Structure"].append("✅ All standard resume sections are present.")

    return suggestions


# ── ATS Score ─────────────────────────────────────────────────────────────────
def compute_ats_score(resume_text: str, job_desc: str) -> int:
    resume_clean = clean_text(resume_text)
    job_clean = clean_text(job_desc)

    resume_kw = set(extract_keywords_tfidf(resume_clean, top_n=20))
    job_kw = set(extract_keywords_tfidf(job_clean, top_n=20))

    keyword_score = len(resume_kw & job_kw) / max(len(job_kw), 1) * 40
    action_score = min(sum(1 for v in ACTION_VERBS if v in resume_clean) / 5, 1) * 30
    structure_score = (len(SECTIONS) - len(analyze_resume_structure(resume_text))) / len(SECTIONS) * 30

    return int(keyword_score + action_score + structure_score)


# ── Diff Viewer ───────────────────────────────────────────────────────────────
def generate_diff(old: str, new: str) -> str:
    d = difflib.Differ()
    diff = list(d.compare(old.splitlines(), new.splitlines()))
    return "\n".join(diff)


# ── Download Link ─────────────────────────────────────────────────────────────
def get_download_link(content: str, filename: str, label: str) -> str:
    b64 = base64.b64encode(content.encode()).decode()
    return f'<a href="data:file/txt;base64,{b64}" download="{filename}">{label}</a>'


# ═══════════════════════════════════════════════════════════════════════════════
#  STREAMLIT UI
# ═══════════════════════════════════════════════════════════════════════════════

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/color/96/resume.png", width=80)
    st.title("Resume Optimizer")
    st.markdown(
        "Upload your **resume** and a **job description** to get AI-powered "
        "suggestions that improve ATS compatibility and overall impact."
    )
    st.markdown("---")
    st.markdown("**Supported formats:** PDF, DOCX")
    st.markdown("**Built with:** Streamlit · spaCy · TF-IDF · PyPDF2")
    st.markdown("---")
    st.caption("Archie Srivastava & Nipun Chawla · TIET Patiala")

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(
    "<h1 style='text-align:center;'>📄 Resume Optimization Tool</h1>",
    unsafe_allow_html=True,
)
st.markdown(
    "<p style='text-align:center; color:grey;'>Powered by NLP & Machine Learning</p>",
    unsafe_allow_html=True,
)
st.markdown("---")

# ── File Upload ───────────────────────────────────────────────────────────────
col1, col2 = st.columns(2)
with col1:
    st.subheader("📂 Upload Resume")
    resume_file = st.file_uploader("Resume (PDF or DOCX)", type=["pdf", "docx"], key="resume")

with col2:
    st.subheader("📋 Upload Job Description")
    jd_file = st.file_uploader("Job Description (PDF or DOCX)", type=["pdf", "docx"], key="jd")

st.markdown("---")

# ── Analyze Button ────────────────────────────────────────────────────────────
analyze = st.button("🚀 Optimize Resume", use_container_width=True, type="primary")

if analyze:
    if not resume_file or not jd_file:
        st.warning("⚠️ Please upload both a resume and a job description.")
        st.stop()

    with st.spinner("Analyzing your resume…"):
        resume_text = extract_text(resume_file)
        jd_text = extract_text(jd_file)

        if not resume_text.strip():
            st.error("Could not extract text from the resume. Please check the file.")
            st.stop()
        if not jd_text.strip():
            st.error("Could not extract text from the job description. Please check the file.")
            st.stop()

        score = compute_ats_score(resume_text, jd_text)
        suggestions = suggest_improvements(resume_text, jd_text)
        entities = extract_entities(resume_text)
        resume_keywords = extract_keywords_tfidf(clean_text(resume_text), top_n=15)
        jd_keywords = extract_keywords_tfidf(clean_text(jd_text), top_n=15)

    # ── ATS Score ─────────────────────────────────────────────────────────────
    st.markdown("## 🎯 ATS Compatibility Score")
    score_color = "green" if score >= 70 else "orange" if score >= 40 else "red"
    st.markdown(
        f"<h2 style='color:{score_color}; text-align:center;'>{score}/100</h2>",
        unsafe_allow_html=True,
    )
    st.progress(score / 100)
    if score >= 70:
        st.success("Your resume is well-optimized for ATS systems. Keep it up!")
    elif score >= 40:
        st.warning("Your resume needs some improvements to pass ATS filters.")
    else:
        st.error("Your resume needs significant optimization to pass ATS filters.")

    st.markdown("---")

    # ── Suggestions ───────────────────────────────────────────────────────────
    st.markdown("## 💡 Optimization Suggestions")
    icons = {
        "Keywords": "🔑",
        "Action Verbs": "⚡",
        "Quantifiable Achievements": "📊",
        "Resume Structure": "🏗️",
    }
    for category, tips in suggestions.items():
        with st.expander(f"{icons.get(category, '📌')} {category}", expanded=True):
            for tip in tips:
                st.markdown(f"- {tip}")

    st.markdown("---")

    # ── Keyword Analysis ──────────────────────────────────────────────────────
    st.markdown("## 🔍 Keyword Analysis")
    kw_col1, kw_col2 = st.columns(2)
    with kw_col1:
        st.subheader("Resume Keywords")
        st.write(", ".join(resume_keywords) if resume_keywords else "None detected")
    with kw_col2:
        st.subheader("Job Description Keywords")
        st.write(", ".join(jd_keywords) if jd_keywords else "None detected")

    missing = set(jd_keywords) - set(resume_keywords)
    if missing:
        st.warning(f"**Missing keywords:** {', '.join(missing)}")

    st.markdown("---")

    # ── Named Entities ────────────────────────────────────────────────────────
    st.markdown("## 🏷️ Named Entities in Resume")
    if entities:
        entity_cols = st.columns(min(len(entities), 3))
        for i, (label, values) in enumerate(entities.items()):
            with entity_cols[i % 3]:
                st.markdown(f"**{label}**")
                st.write(", ".join(values[:5]))
    else:
        st.info("No named entities detected.")

    st.markdown("---")

    # ── Resume Preview ────────────────────────────────────────────────────────
    st.markdown("## 📄 Extracted Resume Text")
    with st.expander("View extracted resume text"):
        st.text_area("Resume Content", resume_text, height=300)

    # ── Download ──────────────────────────────────────────────────────────────
    st.markdown("## 📥 Download")
    suggestions_text = "\n\n".join(
        f"{cat}:\n" + "\n".join(f"  - {t}" for t in tips)
        for cat, tips in suggestions.items()
    )
    full_report = (
        f"ATS Score: {score}/100\n\n"
        f"=== SUGGESTIONS ===\n{suggestions_text}\n\n"
        f"=== RESUME KEYWORDS ===\n{', '.join(resume_keywords)}\n\n"
        f"=== JOB KEYWORDS ===\n{', '.join(jd_keywords)}"
    )
    st.markdown(
        get_download_link(full_report, "optimization_report.txt", "⬇️ Download Optimization Report"),
        unsafe_allow_html=True,
    )

# 📄 Resume Optimization Tool

An AI-powered web application that analyzes resumes against job descriptions to improve **ATS compatibility** and overall impact.

Built with **Streamlit**, **spaCy**, **TF-IDF**, and **PyPDF2**.

> **Project by:** Archie Srivastava (102303882) & Nipun Chawla (102303111)  
> **Department of Artificial Intelligence, Thapar Institute of Engineering & Technology, Patiala**

---

## 🚀 Features

- **ATS Compatibility Score** — Scores your resume out of 100
- **Keyword Gap Analysis** — Identifies keywords missing from your resume vs. the job description (TF-IDF)
- **Action Verb Detection** — Flags weak or insufficient action verb usage
- **Quantifiable Achievement Check** — Highlights sentences that need measurable metrics
- **Resume Structure Evaluation** — Checks for standard sections (Experience, Education, Skills, Projects, etc.)
- **Named Entity Recognition** — Extracts organizations, dates, locations using spaCy
- **Download Report** — Export a full optimization report as a `.txt` file

---

## 🛠️ Tech Stack

| Component | Library |
|-----------|---------|
| Web UI | Streamlit |
| PDF Parsing | PyPDF2 |
| DOCX Parsing | python-docx |
| NLP / NER | spaCy (`en_core_web_sm`) |
| Keyword Extraction | scikit-learn (TF-IDF) |

---

## 📦 Installation & Running Locally

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/resume-optimizer.git
cd resume-optimizer
```

### 2. Create a virtual environment (recommended)
```bash
python -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the app
```bash
streamlit run app.py
```

The app will open at `http://localhost:8501`

---

## ☁️ Deploy on Streamlit Cloud

1. Push this repository to GitHub
2. Go to [streamlit.io/cloud](https://streamlit.io/cloud) and sign in
3. Click **New app** → Select your repo → Set `app.py` as the main file
4. Click **Deploy**

The `en_core_web_sm` spaCy model is included in `requirements.txt` and will install automatically on Streamlit Cloud.

---

## 📂 Project Structure

```
resume-optimizer/
├── app.py               # Main Streamlit application
├── requirements.txt     # Python dependencies
└── README.md            # This file
```

---

## 🔄 Workflow

```
Upload Resume + Job Description
        ↓
   Extract Text (PDF/DOCX)
        ↓
   Clean & Preprocess
        ↓
   TF-IDF Keyword Extraction
   spaCy NER
   Action Verb Detection
   Structure Check
        ↓
   Generate ATS Score + Suggestions
        ↓
   Display Results + Download Report
```

---

## 🔮 Future Work

- Integration with LinkedIn / Indeed for real-time job imports
- Advanced ML models for deeper personalization
- Cover letter generation
- Multi-language support

---

## 📄 License

This project is for academic purposes. Feel free to fork and build on it.

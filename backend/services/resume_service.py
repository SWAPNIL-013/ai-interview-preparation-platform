# """
# Resume Screening Service (CLEAN + FIXED)
# Pipeline: PDF/DOCX -> text extraction (PyMuPDF) -> LLM JSON -> normalization -> comparison
# """
# import sys, os
# sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

# import io
# import json
# from backend.services.llm_service import llm_json


# # ─── Utils ─────────────────────────────────────────

# def safe_text(text: str) -> str:
#     return text.replace("{", "{{").replace("}", "}}")


# def normalize_resume_json(data: dict) -> dict:
#     skills = data.get("skills", [])

#     if isinstance(skills, dict):
#         skills = skills.get("technical", []) + skills.get("soft", [])
#     elif not isinstance(skills, list):
#         skills = []

#     return {
#         "name": data.get("name") or data.get("full_name") or "",
#         "email": data.get("email") or data.get("mail") or "",
#         "phone": data.get("phone") or data.get("mobile") or "",
#         "location": data.get("location") or "",
#         "summary": data.get("summary") or "",
#         "education": data.get("education") or [],
#         "experience": data.get("experience") or [],
#         "skills": skills,
#         "projects": data.get("projects") or [],
#         "certifications": data.get("certifications") or [],
#         "achievements": data.get("achievements") or [],
#         "languages": data.get("languages") or [],
#     }


# def normalize_jd_json(data: dict) -> dict:
#     return {
#         "job_title": data.get("job_title") or "",
#         "company": data.get("company") or "",
#         "location": data.get("location") or "",
#         "experience_required": data.get("experience_required") or "",
#         "education_required": data.get("education_required") or "",
#         "required_skills": data.get("required_skills") or [],
#         "preferred_skills": data.get("preferred_skills") or [],
#         "responsibilities": data.get("responsibilities") or [],
#         "domain": data.get("domain") or "",
#         "employment_type": data.get("employment_type") or "",
#     }


# # ─── TEXT EXTRACTION (FIXED) ───────────────────────

# def extract_text_from_pdf(file_bytes: bytes) -> str:
#     import fitz  # PyMuPDF
#     text = ""
#     with fitz.open(stream=file_bytes, filetype="pdf") as doc:
#         for page in doc:
#             text += page.get_text()
#     return text


# def extract_text_from_docx(file_bytes: bytes) -> str:
#     from docx import Document
#     doc = Document(io.BytesIO(file_bytes))
#     return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


# def extract_text(file_bytes: bytes, filename: str) -> str:
#     ext = filename.lower().split(".")[-1]
#     if ext == "pdf":
#         return extract_text_from_pdf(file_bytes)
#     elif ext in ("docx", "doc"):
#         return extract_text_from_docx(file_bytes)
#     return file_bytes.decode("utf-8", errors="ignore")


# # ─── PROMPTS (SIMPLIFIED) ─────────────────────────

# RESUME_PROMPT = """
# Extract structured data from resume.

# Return ONLY valid JSON:

# {
#   "name": "",
#   "email": "",
#   "phone": "",
#   "location": "",
#   "summary": "",
#   "education": [{"degree": "", "institution": "", "year": ""}],
#   "experience": [{"title": "", "company": "", "duration": ""}],
#   "skills": [],
#   "projects": [{"name": "", "description": "", "technologies": []}],
#   "certifications": [],
#   "achievements": [],
#   "languages": []
# }

# Rules:
# - Skills must be a single list
# - Extract email using @
# - Extract phone if present

# RESUME:
# {resume}
# """


# JD_PROMPT = """
# Extract structured data from job description.

# Return ONLY valid JSON:

# {
#   "job_title": "",
#   "company": "",
#   "location": "",
#   "experience_required": "",
#   "education_required": "",
#   "required_skills": [],
#   "preferred_skills": [],
#   "responsibilities": [],
#   "domain": "",
#   "employment_type": ""
# }

# JD:
# {jd}
# """


# # ─── LLM CALLS ───────────────────────────────────

# def extract_resume_json(resume_text: str) -> dict:
#     prompt = RESUME_PROMPT.format(resume=safe_text(resume_text[:8000]))
#     raw = llm_json(prompt)

#     print("\n RAW LLM OUTPUT:", raw)

#     return normalize_resume_json(raw)


# def extract_jd_json(jd_text: str) -> dict:
#     prompt = JD_PROMPT.format(jd=safe_text(jd_text[:6000]))
#     raw = llm_json(prompt)
#     return normalize_jd_json(raw)


# def compare_and_score(resume_json: dict, jd_json: dict) -> dict:
#     prompt = f"""
# Compare resume vs JD.

# Return ONLY valid JSON:
# {{
#   "overall_score": 0,
#   "grade": "",
#   "section_scores": {{}},
#   "strengths": [],
#   "weaknesses": [],
#   "suggestions": [],
#   "hiring_recommendation": "",
#   "summary_remark": ""
# }}

# RESUME:
# {safe_text(json.dumps(resume_json))}

# JD:
# {safe_text(json.dumps(jd_json))}
# """
#     return llm_json(prompt)


# # ─── PIPELINE ────────────────────────────────────

# def run_resume_pipeline(resume_bytes, resume_filename, jd_bytes, jd_filename):
#     print("Pipeline started...")

#     resume_text = extract_text(resume_bytes, resume_filename)
#     print("Extracting resume text...")
#     print("\n EXTRACTED TEXT:\n", resume_text[:500])

#     jd_text = extract_text(jd_bytes, jd_filename)
#     print("Extracting JD text...")
#     print("\n EXTRACTED TEXT:\n", jd_text[:500])

#     resume_json = extract_resume_json(resume_text)
#     print("Extracting resume JSON...")
#     print("\n EXTRACTED JSON:\n", resume_json[:500])
#     jd_json = extract_jd_json(jd_text)
#     print("Extracting JD JSON...")
#     print("\n EXTRACTED JSON:\n", jd_json[:500])

#     print("\n FINAL RESUME JSON:", resume_json)

#     evaluation = compare_and_score(resume_json, jd_json)
#     print("Comparing and scoring...")
#     print("\n EVALUATION:\n", evaluation[:500])

#     return {
#         "resume_text": resume_text,
#         "jd_text": jd_text,
#         "resume_json": resume_json,
#         "jd_json": jd_json,
#         "evaluation": evaluation,
#         "score": evaluation.get("overall_score", 0),
#         "remarks": evaluation.get("section_scores", {}),
#         "suggestions": evaluation.get("suggestions", []),
#     }
"""
Resume Screening Service (IMPROVED + STABLE)
Pipeline:
PDF/DOCX → text extraction → LLM JSON → normalization → scoring (Python controlled)
"""

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

import io
import json
from backend.services.llm_service import llm_json


# ─── UTILS ─────────────────────────────────────────

def safe_text(text: str) -> str:
    return text.replace("{", "{{").replace("}", "}}")


def safe_json_parse(llm_output):
    """Safely parse LLM output into JSON"""
    if isinstance(llm_output, dict):
        return llm_output

    try:
        return json.loads(llm_output)
    except Exception:
        print("⚠️ LLM returned invalid JSON")
        return {}


# ─── NORMALIZATION ─────────────────────────────────

def normalize_resume_json(data: dict) -> dict:
    skills = data.get("skills", [])

    if isinstance(skills, dict):
        skills = skills.get("technical", []) + skills.get("soft", [])
    elif not isinstance(skills, list):
        skills = []

    return {
        "name": data.get("name", ""),
        "email": data.get("email", ""),
        "phone": data.get("phone", ""),
        "location": data.get("location", ""),
        "summary": data.get("summary", ""),
        "skills": skills,
        "education": data.get("education", []),
        "experience": data.get("experience", []),
        "projects": data.get("projects", []),
        "certifications": data.get("certifications", []),
        "achievements": data.get("achievements", []),
        "languages": data.get("languages", []),
        "urls": data.get("urls", []),
    }


def normalize_jd_json(data: dict) -> dict:
    return {
        "job_title": data.get("job_title") or data.get("title", ""),
        "company": data.get("company", ""),
        "location": data.get("location", ""),
        "experience_required": data.get("experience_required") or data.get("experience", ""),
        "education_required": data.get("education_required") or data.get("education", ""),
        "required_skills": data.get("required_skills") or data.get("skills", []),
        "preferred_skills": data.get("preferred_skills", []),
        "responsibilities": data.get("responsibilities", []),
        "tools": data.get("tools", []),
        "domain": data.get("domain", ""),
    }


# ─── TEXT EXTRACTION ───────────────────────────────

def extract_text_from_pdf(file_bytes: bytes) -> str:
    import fitz
    text = ""
    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        for page in doc:
            text += page.get_text()
    return text


def extract_text_from_docx(file_bytes: bytes) -> str:
    from docx import Document
    doc = Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def extract_text(file_bytes: bytes, filename: str) -> str:
    ext = filename.lower().split(".")[-1]
    if ext == "pdf":
        return extract_text_from_pdf(file_bytes)
    elif ext in ("docx", "doc"):
        return extract_text_from_docx(file_bytes)
    return file_bytes.decode("utf-8", errors="ignore")


# ─── PROMPTS (UPGRADED LIKE FILE 2) ───────────────

RESUME_PROMPT = """
You are a strict resume parser.

Return ONLY valid JSON. No explanation. No markdown.

Rules:
- Include ONLY professional work experience (no internships unless explicitly work)
- Do NOT include hackathons, competitions, extracurriculars in experience
- Missing fields → empty string "" or empty list []
- Skills must be a flat list
- Extract email and phone correctly
- Extract location ONLY from summary/contact section
- Include only professional links (GitHub, LinkedIn, portfolio)

Schema:
{
  "name": "",
  "email": "",
  "phone": "",
  "location": "",
  "summary": "",
  "skills": [],
  "education": [{"degree": "", "institution": "", "year": ""}],
  "experience": [{"title": "", "company": "", "duration": ""}],
  "projects": [{"name": "", "description": "", "technologies": []}],
  "certifications": [],
  "achievements": [],
  "languages": [],
  "urls": []
}

Resume:
{resume}
"""


JD_PROMPT = """
You are an intelligent job description parser.

Return ONLY valid JSON.

Guidelines:
- Extract meaningful hiring-related fields only
- Keep keys clean and concise
- Include skills, tools, education, responsibilities, experience

Example:
{
  "job_title": "",
  "skills": [],
  "tools": [],
  "education": "",
  "experience": "",
  "responsibilities": []
}

Job Description:
{jd}
"""


# ─── LLM CALLS ───────────────────────────────────

def extract_resume_json(resume_text: str) -> dict:
    prompt = RESUME_PROMPT.format(resume=safe_text(resume_text[:8000]))
    raw = llm_json(prompt)

    if isinstance(raw, dict) and raw.get("error"):
        print(f"[LLM ERROR] {raw.get('error')}")
        return normalize_resume_json({})

    parsed = safe_json_parse(raw)
    return normalize_resume_json(parsed)


def extract_jd_json(jd_text: str) -> dict:
    prompt = JD_PROMPT.format(jd=safe_text(jd_text[:6000]))
    raw = llm_json(prompt)

    if isinstance(raw, dict) and raw.get("error"):
        print(f"[LLM ERROR] {raw.get('error')}")
        return normalize_jd_json({})

    parsed = safe_json_parse(raw)
    return normalize_jd_json(parsed)


# ─── SCORING (PYTHON CONTROLLED) ───────────────────

def compare_and_score(resume_json: dict, jd_json: dict) -> dict:

    prompt = f"""
Compare Resume and Job Description.

Return STRICT JSON:
{{
  "field_scores": {{
    "skills": 0,
    "experience": 0,
    "education": 0,
    "tools": 0
  }},
  "strengths": [],
  "weaknesses": [],
  "suggestions": [],
  "summary": ""
}}

RESUME:
{json.dumps(resume_json)}

JD:
{json.dumps(jd_json)}
"""

    raw = llm_json(prompt)
    result = safe_json_parse(raw)

    field_scores = result.get("field_scores", {})

    # ---- deterministic scoring ----
    weights = {
        "skills": 0.4,
        "experience": 0.3,
        "education": 0.2,
        "tools": 0.1,
    }

    total = 0
    for k, v in field_scores.items():
        try:
            total += float(v) * weights.get(k, 0)
        except:
            continue

    result["overall_score"] = round(total, 2)

    return result


# ─── PIPELINE ────────────────────────────────────

def run_resume_pipeline(resume_bytes, resume_filename, jd_bytes, jd_filename):
    print("🚀 Pipeline started...")

    resume_text = extract_text(resume_bytes, resume_filename)
    print("\n📄 Resume Text Preview:\n", resume_text[:500])

    jd_text = extract_text(jd_bytes, jd_filename)
    print("\n📋 JD Text Preview:\n", jd_text[:500])

    resume_json = extract_resume_json(resume_text)
    print("\n✅ Resume JSON:\n", json.dumps(resume_json, indent=2)[:500])

    jd_json = extract_jd_json(jd_text)
    print("\n✅ JD JSON:\n", json.dumps(jd_json, indent=2)[:500])

    evaluation = compare_and_score(resume_json, jd_json)
    print("\n📊 Evaluation:\n", json.dumps(evaluation, indent=2)[:500])

    return {
        "resume_text": resume_text,
        "jd_text": jd_text,
        "resume_json": resume_json,
        "jd_json": jd_json,
        "evaluation": evaluation,
        "score": evaluation.get("overall_score", 0),
        "remarks": evaluation.get("field_scores", {}),
        "suggestions": evaluation.get("suggestions", []),
    }
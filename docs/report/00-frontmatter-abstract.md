# Project Report — Frontmatter & Abstract

## Title Page (Human Placeholders — H-9)
- **Project Title:** AI-Powered College FAQ Chatbot for JCET Hubballi
- **College Name:** `[PLACEHOLDER: College Name — Jain College of Engineering and Technology, Hubballi]`
- **Department:** `[PLACEHOLDER: Department Name, e.g. Department of Computer Science & Engineering]`
- **Academic Year:** `[PLACEHOLDER: Academic Year, e.g. 2026-2027]`
- **Team Members & USNs:**
  - `[PLACEHOLDER: Student 1 Name — USN]`
  - `[PLACEHOLDER: Student 2 Name — USN]`
  - `[PLACEHOLDER: Student 3 Name — USN]`
  - `[PLACEHOLDER: Student 4 Name — USN]`
- **Project Guide:** `[PLACEHOLDER: Guide Name & Designation]`
- **Head of Department:** `[PLACEHOLDER: HOD Name]`

## Certificate & Declaration (Human Placeholders — H-9)
- `[PLACEHOLDER: Certificate text signed by Guide, HOD, Principal, and Examiners]`
- `[PLACEHOLDER: Student Declaration of original work]`
- `[PLACEHOLDER: Acknowledgement]`

## Abstract
Students and prospective applicants of Jain College of Engineering and Technology (JCET), Hubballi frequently seek accurate, timely answers regarding admissions, intake, library timings, placements, transport, and office contacts. Manual telephone/office inquiries create bottlenecks, while generic large-language-model (LLM) chatbots risk fabricating fees, dates, or contact numbers. This project implements an accurate, privacy-preserving, ₹0-budget web FAQ chatbot using Python 3.12 (Flask), vanilla ES-module frontend assets, and Supabase Postgres with `pgvector`, hosted on Vercel Hobby. A pure-Python word and character n-gram TF-IDF lexical engine (`0 MB` added dependencies) handles high-confidence queries offline, while optional flag-gated Gemini embeddings and a strictly grounded JSON composer handle semantic and compound queries only when enabled and within daily budgets. On the development golden split, lexical retrieval achieves `92.86%` Top-1 accuracy, `100.00%` Top-3 accuracy, and `0.00%` out-of-scope false-answer rate; the grounding validator achieves `32/32` expected classifications with `0` ungrounded violations accepted.

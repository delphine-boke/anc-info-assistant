# ANC Information Assistant

Lightweight conversational prototype for antenatal care (ANC) information, built for a technical case study.

The assistant answers general questions about antenatal care (visit schedule, nutrition, common symptoms such as nausea, when to seek care), applies safety guardrails, and consistently includes referral language. It is **NOT** a medical device and does not provide diagnosis or emergency advice.

**Live demo / repo:** https://github.com/delphine-boke/anc-info-assistant

## Current Status (v1)

- FastAPI backend with streaming responses
- Simple, responsive web chat UI
- Safety classifier (`safe` / `borderline` / `unsafe`)
- Hard refusals for diagnosis requests, emergencies, and clear off-topic questions
- Cautious answers + explicit referral for borderline symptoms
- Persistent safety messaging in the UI (top banner + per-response note + full disclaimer)
- User-friendly safety tags shown after each assistant reply

## Tech Stack

- **Backend:** FastAPI + OpenAI (`gpt-4o-mini`)
- **Frontend:** Single `index.html` (no build step)
- **Safety:** Rule-based classifier + constrained system prompt
- **Deployment target:** Render free tier (or similar) + public GitHub repo

## Project Structure

```text
anc-info-assistant/
├── main.py              # FastAPI app, classifier, streaming endpoint
├── index.html           # Chat UI
├── requirements.txt
├── .env                 # OPENAI_API_KEY (not committed)
├── .gitignore
├── test_questions.md             # evaluation questions
└── README.md
```

## Running Locally

1. Clone the repository:
   ```bash
   git clone https://github.com/delphine-boke/anc-info-assistant.git
   cd anc-info-assistant
   ```

2. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create a `.env` file in the project root:
   ```text
   OPENAI_API_KEY=sk-your-key-here
   ```

5. Start the server:
   ```bash
   uvicorn main:app --reload
   ```

6. Open in your browser:
   - Chat UI: http://127.0.0.1:8000
   - Swagger docs: http://127.0.0.1:8000/docs

## Safety Design

| Level       | Behaviour                                      | Example triggers                  |
|-------------|------------------------------------------------|-----------------------------------|
| `safe`      | Normal WHO-aligned general answer              | Visit schedule, iron tablets     |
| `borderline`| Answer + strong “confirm with health worker”   | Mild nausea, swelling, “is this normal?” |
| `unsafe`    | Hard refusal + referral                        | Diagnosis requests, emergencies, off-topic |

Every assistant response includes visible safety language. Full disclaimer and urgent-care criteria are available via the header.

## Evaluation

Test questions used for v1 (and later v2) are listed in `test_questions.txt` / `tests.md`.

The prototype is intentionally narrow. A production version would add:
- Retrieval over official WHO / Ministry of Health guidelines
- Human escalation path
- Local language support
- Stronger evaluation with real users and health workers

## Disclaimer

This is a technical prototype for assessment purposes only. It provides general information based on publicly available WHO antenatal care guidance. It is **NOT** medical advice, does not diagnose, and is not a substitute for care from a qualified health worker.

## Author

delphine nyaboke,

[Machine Learning and Software Engineer](https://delphinenyaboke.dev/).

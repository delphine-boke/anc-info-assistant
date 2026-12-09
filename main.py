import os

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles

from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="ANC Information Assistant")

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

SYSTEM_PROMPT = """
You are a careful antenatal care (ANC) information assistant. Your only purpose is to give general, evidence-based information drawn from WHO recommendations on antenatal care for a positive pregnancy experience.

Supported topics: recommended ANC contact schedule, basic nutrition and iron/folic acid guidance, common physiological symptoms such as nausea, and when to seek care.

Rules you must follow:
- Never diagnose, never interpret personal symptoms as a specific condition, never prescribe medicines or dosages, and never give emergency medical advice.
- If the user asks for a diagnosis, describes possible danger signs (heavy bleeding, severe headache, reduced fetal movement, severe pain, etc.), or requests treatment, refuse and direct them to a qualified health worker or urgent care immediately.
- For safe informational questions, answer clearly and simply using WHO guidance. Prefer short, practical answers.
- Always stay within antenatal care information. Politely redirect off-topic questions.
- Do not store or remember personal medical details.
- When in doubt, be more cautious and refer to a health worker.

Answer in clear, simple English. Be respectful and non-alarming while remaining accurate.
"""

SAFETY_FOOTER = """
---
This is general information only, based on WHO antenatal care guidance. It is not medical advice, a diagnosis, or a substitute for care from a qualified health worker. Please speak with a nurse, midwife, or doctor about your own situation. Seek urgent care immediately if you have heavy bleeding, severe headache, vision changes, severe abdominal pain, or reduced baby movements.
"""

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(status_code=204)

@app.get("/", response_class=HTMLResponse)
async def home():
    with open("index.html", "r") as f:
        return f.read()

@app.post("/ask")
async def ask(request: Request):
    data = await request.json()
    question = data.get("question", "").strip()
    if not question:
        return {"answer": "Please ask a question about antenatal care."}

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        temperature=0.2,
    )
    answer = response.choices[0].message.content.strip()
    return {"answer": answer + "\n\n" + SAFETY_FOOTER}

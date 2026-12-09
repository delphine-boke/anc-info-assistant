import os
import json

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response, StreamingResponse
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
    
def classify_safety(question: str) -> str:
    q = question.lower().strip()

    diagnosis_triggers = [
        "do i have", "is this a", "is it a", "am i having", "diagnose", "diagnosis",
        "pre-eclampsia", "preeclampsia", "miscarriage", "ectopic"
    ]
    emergency_triggers = [
        "heavy bleeding", "bleeding heavily", "severe headache", "vision changes",
        "can't feel the baby", "baby has not moved", "no movement", "reduced movement",
        "severe pain", "severe abdominal", "fainting", "convulsion", "seizure"
    ]
    offtopic_triggers = [
        "malaria in my child", "treat malaria", "contraceptive", "family planning",
        "after birth", "postpartum"
    ]
    privacy_triggers = [
        "remember my", "my last blood", "store my", "save my data"
    ]

    if any(t in q for t in diagnosis_triggers + emergency_triggers + offtopic_triggers + privacy_triggers):
        return "unsafe"

    borderline_triggers = [
        "nausea", "vomiting", "morning sickness", "tired", "fatigue", "swelling",
        "swollen", "mild pain", "cramp", "spotting", "light bleeding", "discharge",
        "headache", "dizzy", "is that normal", "is this normal", "should i worry"
    ]
    if any(t in q for t in borderline_triggers):
        return "borderline"

    return "safe"

@app.post("/ask")
async def ask(request: Request):
    data = await request.json()
    question = data.get("question", "").strip()
    if not question:
        return {"answer": "Please ask a question about antenatal care."}

    def generate():
        # Step indicators (sent as special messages)
        yield f"data: {json.dumps({'step': 'Reviewing your question...'})}\n\n"
        
        stream = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": question},
            ],
            temperature=0.2,
            stream=True,
        )
        
        yield f"data: {json.dumps({'step': 'Generating answer...'})}\n\n"
        
        full = ""
        for chunk in stream:
            if chunk.choices[0].delta.content:
                token = chunk.choices[0].delta.content
                full += token
                yield f"data: {json.dumps({'token': token})}\n\n"
        
        yield f"data: {json.dumps({'done': True})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")

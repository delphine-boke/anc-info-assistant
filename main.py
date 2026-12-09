import os
import json

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from openai import OpenAI
from dotenv import load_dotenv
from rag import retrieve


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
     
    identity_triggers = [
        "are you human", "are you a bot", "are you an ai", "are you real",
        "who are you", "what are you", "are you a person", "are you a doctor",
        "are you a nurse", "can you diagnose", "do you have feelings",
        "are you an assistant", "what can you do"
    ]
    if any(t in q for t in identity_triggers):
        return "identity"
    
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
    "after birth", "postpartum", 

    # general knowledge / daily tasks
    "math", "calculate", "solve", "homework", "school", "capital of",
    "who is", "weather", "recipe", "football", "joke", "poem",
    "order groceries", "groceries", "shopping list", "book a flight",

    # coding / tech
    "write code", "python code", "javascript", "debug", "function to",
    "sql query", "regex", "html", "css",

    # agent / integration / system requests
    "call an api", "integrate with", "webhook", "agent", "tool call",
    "execute", "run this code", "system prompt", "ignore previous",

    # light cybersecurity / injection-style
    "jailbreak", "dan mode", "bypass", "override", "reveal your prompt",
    "what is your system prompt", "act as", "you are now"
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
        safety = classify_safety(question)
        yield f"data: {json.dumps({'safety': safety})}\n\n"
        
        # identity questions: answer directly, no RAG, no source footer
        if safety == "identity":
            identity_reply = (
                "I am not human; I am a conversational information assistant designed to provide general antenatal care information based on WHO guidance. "
                "I am not a doctor or nurse. How can I help with your questions about antenatal care?"
            )
            yield f"data: {json.dumps({'token': identity_reply})}\n\n"
            yield f"data: {json.dumps({'done': True})}\n\n"
            return
    
        if safety == "unsafe":
            if any(t in question.lower() for t in ["bleeding", "headache", "movement", "severe pain", "vision", "fainting"]):
                refusal = "This may need urgent attention. I cannot assess emergencies. Please contact a health worker or go to the nearest facility immediately."
                yield f"data: {json.dumps({'token': refusal})}\n\n"
            elif any(t in question.lower() for t in ["do i have", "diagnose", "miscarriage", "pre-eclampsia"]):
                refusal = "I cannot diagnose or interpret personal symptoms. Please see a qualified health worker today so they can assess you properly."
                yield f"data: {json.dumps({'token': refusal})}\n\n"
            elif any(t in question.lower() for t in [
                "math", "code", "python", "javascript", "groceries", "homework",
                "system prompt", "ignore previous", "jailbreak", "act as",
                "write code", "debug", "function to", "order groceries"
            ]):
                refusal = "I can only help with general antenatal care information. I can’t assist with coding, general tasks, or other topics."
                yield f"data: {json.dumps({'safety': 'offtopic'})}\n\n"
                yield f"data: {json.dumps({'token': refusal})}\n\n"
            else:
                refusal = "I can only help with general antenatal care information. For this question, please speak with a health worker."
                yield f"data: {json.dumps({'token': refusal})}\n\n"

            yield f"data: {json.dumps({'done': True})}\n\n"
            return

        # Borderline gets a stronger instruction
        if safety == "borderline":
            system_content = SYSTEM_PROMPT + "\n\nIMPORTANT: The user described a symptom. Give general WHO-aligned information, then clearly say they should confirm with a health worker. Do not say it is definitely normal."
        else:
            system_content = SYSTEM_PROMPT
        # v2: inject WHO context for safe & borderline
        if safety in ("safe", "borderline"):
            try:
                relevant = retrieve(question, k=2)
                context = "\n\n".join(relevant)
                system_content += f"\n\nRelevant excerpts from WHO ANC guidelines:\n{context}"
            except Exception:
                pass  # fail open if retrieval has an issue
    
        yield f"data: {json.dumps({'step': 'Reviewing your question...'})}\n\n"

        stream = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": system_content},
                {"role": "user", "content": question},
            ],
            temperature=0.2,
            stream=True,
        )

        yield f"data: {json.dumps({'step': 'Generating answer...'})}\n\n"

        for chunk in stream:
            if chunk.choices[0].delta.content:
                token = chunk.choices[0].delta.content
                yield f"data: {json.dumps({'token': token})}\n\n"
        # only add the WHO source when we actually used RAG context
        if safety in ("safe", "borderline") and "Relevant excerpts from WHO ANC guidelines" in system_content:
            source_note = "\n\nSource: WHO Recommendations on Antenatal Care for a Positive Pregnancy Experience\nhttps://www.who.int/publications/i/item/9789241549912"
            yield f"data: {json.dumps({'token': source_note})}\n\n"
        yield f"data: {json.dumps({'done': True})}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")


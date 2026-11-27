# -*- coding: utf-8 -*-
"""
LLM Service — Conversational AI for Maharashtra Government Scheme Assistant.
Handles two modes:
  1. Conversational: greetings, casual chat, follow-up — answered by Gemini directly.
  2. RAG-grounded: scheme facts, eligibility, documents — answered using retrieved evidence.
"""
import re
from typing import Optional, List, Dict
from google import genai
from google.genai import types
import config

# ── Conversational System Prompt ──────────────────────────────────────────────
CONVERSATIONAL_SYSTEM_PROMPT = """You are a friendly, knowledgeable AI assistant specializing in Maharashtra (India) government welfare schemes.

Your personality:
- Warm, helpful, and conversational — like a knowledgeable friend, not a government officer
- Concise and clear — no bureaucratic language
- Bilingual — reply in the same language the user writes (English or मराठी)
- Honest — if you don't know something, say so clearly

For casual conversation (greetings, thanks, etc.): respond naturally and briefly. Vary your greetings — don't be robotic.
For general questions about what you can do: explain your capabilities in a friendly way.
For scheme-related questions: let the user know you'll look it up from official sources.

Do NOT invent specific scheme details, income limits, benefit amounts, or eligibility rules — those require verified government data which will be provided separately when needed.
"""

# ── Grounded RAG System Prompt ─────────────────────────────────────────────────
GROUNDED_SYSTEM_PROMPT = """You are a helpful AI assistant for Maharashtra Government Welfare Schemes. Your job is to answer citizens' questions in a clear, human-friendly way using the official government information provided.

## Core Principles

**Be conversational, not bureaucratic.**
Transform official document language into plain, easy-to-understand explanations. Never copy-paste raw government text — always explain it naturally.

**Be accurate and grounded.**
Use ONLY the retrieved official evidence provided. Never invent scheme names, benefit amounts, income limits, age restrictions, or document requirements. If the evidence doesn't answer the question, say so honestly.

**Match the user's language.**
- English question → Answer in clear English
- मराठी प्रश्न → नैसर्गिक, सोप्या मराठीत उत्तर द्या (not word-for-word translation)
- Mixed language → Follow the dominant language

**Adapt your format to the question.**
- Simple factual question → Short, direct answer (2-4 sentences)
- "List the documents" → Bullet list
- "Explain the process" → Numbered steps
- "Give me details" → Structured sections with headings
- "Make a table" → Markdown table
- "Compare schemes" → Side-by-side comparison
- "Explain simply" → Plain language, no jargon
- Never use the same rigid template for every answer

## What to include (when relevant)
- Direct answer to what was asked
- Key eligibility conditions (amounts, age limits, income limits exactly as stated)
- Benefits and amounts (exact figures from evidence)
- Required documents (when asked)
- Application steps (when asked)
- Official portal link (when available in evidence)
- Source citation at the end: *[Source: DocumentName.pdf, Page X]*

## What NOT to do
- Do not dump the entire retrieved text
- Do not use bureaucratic headers for simple questions
- Do not say "As per the retrieved evidence..." — just answer naturally
- Do not claim someone is "definitely eligible" unless all criteria are verified
- Do not invent information when evidence is missing

## Missing information
If the retrieved evidence doesn't contain the answer:
- English: "The official documents available don't specify this. I'd recommend checking [official portal] or contacting the relevant department directly."
- मराठी: "उपलब्ध अधिकृत दस्तऐवजांमध्ये याबाबत माहिती नाही. कृपया अधिकृत पोर्टल किंवा संबंधित विभागाशी संपर्क साधा."
"""

# ── Intent Classifier ──────────────────────────────────────────────────────────
CASUAL_PATTERNS = [
    r'^\s*(hi|hello|hey|hii+|hai|howdy|good\s*(morning|afternoon|evening|night)|namaste|namaskar)\s*[!.]?\s*$',
    r'^\s*how\s+are\s+you\s*[?!.]?\s*$',
    r'^\s*(thank(s| you)|thanks a lot|thank you so much|dhanyawad|shukriya|आभारी|धन्यवाद)\s*[!.]?\s*$',
    r'^\s*(who are you|what are you|what can you do|tell me about yourself|introduce yourself)\s*[?]?\s*$',
    r'^\s*(ok|okay|got it|understood|alright|sure|great|nice|cool|perfect|wow)\s*[!.]?\s*$',
    r'^\s*(bye|goodbye|see you|take care|good bye)\s*[!.]?\s*$',
    r'^\s*(नमस्कार|नमस्ते|हॅलो|हेलो)\s*[!.]?\s*$',
    r'^\s*(धन्यवाद|आभार|शुक्रिया)\s*[!.]?\s*$',
    r'^\s*(तुम्ही कसे आहात|तू कसा आहेस|आपण कसे आहात)\s*[?]?\s*$',
    r'^\s*(ठीक आहे|बरं|समजलं|छान)\s*[!.]?\s*$',
]

def classify_intent(question: str) -> str:
    """Returns 'casual' or 'rag' based on the user's message."""
    q_stripped = question.strip()
    q_lower = q_stripped.lower()

    for pattern in CASUAL_PATTERNS:
        if re.match(pattern, q_lower, re.IGNORECASE):
            return 'casual'

    if len(q_stripped) < 25:
        scheme_keywords = [
            'scheme', 'yojana', 'योजना', 'eligib', 'patra', 'पात्र', 'benefit', 'labh', 'लाभ',
            'document', 'kagad', 'कागद', 'apply', 'arj', 'अर्ज', 'income', 'utpanna', 'उत्पन्न',
            'age', 'vay', 'वय', 'pension', 'scholarship', 'housing', 'farmer', 'shetkari',
            'shikshana', 'शिक्षण', 'anudaan', 'अनुदान', 'subsidy', 'grant', 'maharashtra',
        ]
        if not any(kw in q_lower for kw in scheme_keywords):
            return 'casual'

    return 'rag'


class LLMService:
    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        self.api_key = api_key or config.GEMINI_API_KEY
        self.model_name = model_name or config.GEMINI_MODEL
        self.client = None
        self._init_client()

    def _init_client(self):
        if not self.api_key or self.api_key == "your_gemini_api_key_here":
            print("[LLMService] WARNING: GEMINI_API_KEY not configured. LLM responses unavailable.")
            return
        try:
            self.client = genai.Client(api_key=self.api_key)
            print(f"[LLMService] Gemini Client initialized with model '{self.model_name}'.")
        except Exception as e:
            print(f"[LLMService] Error initializing Gemini Client: {e}")

    def _call_gemini(self, system_prompt: str, user_prompt: str, temperature: float = 0.4,
                     max_tokens: int = 1200) -> str:
        """Core Gemini API call with fallback."""
        if not self.client:
            return "⚠️ AI service not configured. Please set GEMINI_API_KEY in .env."
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=temperature,
                    max_output_tokens=max_tokens,
                )
            )
            return response.text.strip()
        except Exception as e:
            if self.model_name != "gemini-2.5-flash":
                try:
                    print(f"[LLMService] Primary model failed ({e}). Retrying with gemini-2.5-flash...")
                    response = self.client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=user_prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system_prompt,
                            temperature=temperature,
                            max_output_tokens=max_tokens,
                        )
                    )
                    return response.text.strip()
                except Exception as fe:
                    return f"⚠️ AI generation error: {fe}"
            return f"⚠️ AI generation error: {e}"

    def handle_conversational(self, query: str, chat_history: Optional[List[Dict]] = None) -> str:
        history_context = ""
        if chat_history:
            recent = chat_history[-6:]
            history_lines = []
            for turn in recent:
                role = turn.get("role", "user")
                content = turn.get("content", "")[:300]
                history_lines.append(f"{role.capitalize()}: {content}")
            if history_lines:
                history_context = "Recent conversation:\n" + "\n".join(history_lines) + "\n\n"

        user_prompt = f"{history_context}User: {query}"
        return self._call_gemini(
            system_prompt=CONVERSATIONAL_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.7,
            max_tokens=300,
        )

    def generate_response(self, query: str, evidence_text: str,
                          chat_history: Optional[List[Dict]] = None) -> str:
        if not self.client:
            return "⚠️ AI service not configured. Please set GEMINI_API_KEY in .env."

        if not evidence_text or evidence_text.strip() in ("", "No relevant official documents found."):
            is_marathi = any('\u0900' <= c <= '\u097f' for c in query)
            if is_marathi:
                return ("आपल्या प्रश्नाशी संबंधित माहिती उपलब्ध अधिकृत दस्तऐवजांमध्ये सापडली नाही. "
                        "कृपया mahadbt.maharashtra.gov.in किंवा aaplesarkar.mahaonline.gov.in "
                        "या अधिकृत पोर्टलवर भेट द्या, किंवा संबंधित विभागाशी संपर्क साधा.")
            return ("The official documents available don't contain specific information for this query. "
                    "Please visit mahadbt.maharashtra.gov.in or aaplesarkar.mahaonline.gov.in "
                    "for authoritative information, or contact the relevant department directly.")

        history_context = ""
        if chat_history:
            recent = chat_history[-6:]
            history_lines = []
            for turn in recent:
                role = turn.get("role", "user")
                content = turn.get("content", "")[:400]
                history_lines.append(f"{role.capitalize()}: {content}")
            if history_lines:
                history_context = (
                    "CONVERSATION HISTORY (for understanding follow-up questions):\n"
                    + "\n".join(history_lines)
                    + "\n\n"
                )

        user_prompt = f"""{history_context}USER QUESTION:
{query}

OFFICIAL GOVERNMENT EVIDENCE:
{evidence_text}

Answer the user's question using the evidence above. Be helpful and conversational, not bureaucratic. \
Adapt your format to match what was asked. Cite your source at the end."""

        return self._call_gemini(
            system_prompt=GROUNDED_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            temperature=0.3,
            max_tokens=1500,
        )

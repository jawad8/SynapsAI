import os

import requests


class OllamaService:
    OLLAMA_URL = os.getenv(
        "OLLAMA_URL",
        "http://localhost:11434/api/generate",
    )
    MODEL = os.getenv("OLLAMA_MODEL", "mistral")

    @staticmethod
    def generate_explanation(clause_text: str, risk_reason: str) -> str:
        prompt = f"""
You are a senior legal risk analysis assistant.

Analyze the following contract clause:

Clause:
\"\"\"{clause_text}\"\"\"

Identified Risk:
{risk_reason}

Provide:
1. Why this clause is risky (business impact).
2. What could go wrong.
3. A safer alternative wording suggestion.

Keep it structured and concise.
"""

        try:
            response = requests.post(
                OllamaService.OLLAMA_URL,
                json={
                    "model": OllamaService.MODEL,
                    "prompt": prompt,
                    "stream": False
                },
                timeout=60
            )

            if response.status_code == 200:
                return response.json().get("response", "").strip()

            return "AI explanation unavailable."

        except Exception as e:
            return f"AI explanation failed: {str(e)}"

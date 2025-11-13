import google.generativeai as genai
from app.core.config import settings


class LLMClient:
    def __init__(self, model_name: str | None = None, temperature: float | None = None):
        genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model_name = model_name or getattr(settings, "LLM_MODEL", "gemini-2.5-flash")
        self.temperature = 0.0 if temperature is None else temperature
        self.model = genai.GenerativeModel(self.model_name)

    def generate(self, prompt: str) -> str:        
        try:
            resp = self.model.generate_content(prompt, temperature=self.temperature)
        except TypeError:
            resp = self.model.generate_content(prompt)
        return (getattr(resp, "text", None) or "").strip()

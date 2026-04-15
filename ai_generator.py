from typing import Dict, List

import requests

from config import AI_KEYS, MAX_RETRIES, REQUEST_TIMEOUT
from logger import get_logger


class AIGenerator:
    def __init__(self) -> None:
        self.logger = get_logger()
        self.providers: Dict[str, List[str]] = AI_KEYS
        self.timeout = REQUEST_TIMEOUT
        self.max_retries = MAX_RETRIES

    def generate_tweet(self, news_text: str) -> str:
        prompt = (
            "Generate one concise crypto tweet in English under 280 chars. "
            "No hashtags spam. Input news:\n"
            f"{news_text}"
        )
        for provider, keys in self.providers.items():
            for key in keys:
                for _ in range(self.max_retries):
                    try:
                        output = self._call_provider(provider, key, prompt)
                        tweet = self._trim_tweet(output)
                        if tweet:
                            return tweet
                    except Exception as exc:
                        self.logger.error("AI error provider=%s: %s", provider, exc)
                        continue

        fallback = self._trim_tweet(news_text)
        self.logger.warning("AI unavailable, using fallback tweet")
        return fallback

    def _call_provider(self, provider: str, key: str, prompt: str) -> str:
        # Minimal stub API contract. Replace URLs/payloads for real providers.
        url = f"https://api.{provider}.com/v1/generate"
        headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
        payload = {"prompt": prompt, "max_tokens": 120}

        response = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()

        text = data.get("text") or data.get("output") or ""
        if not text:
            raise ValueError("Empty AI response")
        return text

    @staticmethod
    def _trim_tweet(text: str) -> str:
        cleaned = " ".join(text.split())
        if len(cleaned) <= 280:
            return cleaned
        return cleaned[:277] + "..."

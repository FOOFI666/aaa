import requests

from config import REQUEST_TIMEOUT
from logger import get_logger


class TwitterClient:
    def __init__(self) -> None:
        self.logger = get_logger()
        self.timeout = REQUEST_TIMEOUT

    def authorize(self, account: dict) -> bool:
        # Stub: real implementation should use official X/Twitter API auth.
        username = account.get("username", "unknown")
        self.logger.info("Authorized account: %s", username)
        return True

    def post_tweet(self, account: dict, text: str) -> bool:
        # Stub call to show requests+timeout+retry style without extra dependencies.
        # Replace endpoint with real Twitter API integration.
        username = account.get("username", "unknown")
        try:
            requests.post(
                "https://httpbin.org/post",
                json={"username": username, "tweet": text},
                timeout=self.timeout,
            ).raise_for_status()
            self.logger.info("Tweet posted by %s: %s", username, text)
            return True
        except Exception as exc:
            self.logger.error("Twitter post error for %s: %s", username, exc)
            return False

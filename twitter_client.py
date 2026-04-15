from __future__ import annotations

import requests
import tweepy

from config import REQUEST_TIMEOUT, TEST_MODE
from logger import get_logger


class TwitterClient:
    def __init__(self) -> None:
        self.logger = get_logger()
        self.timeout = REQUEST_TIMEOUT
        self.test_mode = TEST_MODE
        self._clients: dict[str, tweepy.Client] = {}

    def post_tweet(self, account: dict, text: str) -> bool:
        username = account.get("username", "unknown")
        if self.test_mode:
            self.logger.info("[TEST] %s would post: %s", username, text)
            return True

        try:
            client = self._get_client(account)
            client.create_tweet(text=text)
            self.logger.info("Tweet posted by %s", username)
            return True
        except Exception as exc:
            self.logger.error("Twitter post error for %s: %s", username, exc)
            return False

    def _get_client(self, account: dict) -> tweepy.Client:
        username = account.get("username", "unknown")
        if username in self._clients:
            return self._clients[username]

        session = requests.Session()
        proxy = account.get("proxy")
        if proxy:
            session.proxies = {"http": proxy, "https": proxy}

        session.request = self._with_timeout(session.request)
        client = tweepy.Client(
            consumer_key=account["api_key"],
            consumer_secret=account["api_secret"],
            access_token=account["access_token"],
            access_token_secret=account["access_token_secret"],
            session=session,
        )
        self._clients[username] = client
        return client

    def _with_timeout(self, request_method):
        def wrapped(method, url, **kwargs):
            kwargs.setdefault("timeout", self.timeout)
            return request_method(method, url, **kwargs)

        return wrapped

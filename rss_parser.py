import threading
import time
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional

import requests

from config import NEWS_MEMORY_SIZE, REQUEST_TIMEOUT, RSS_FEEDS, RSS_POLL_INTERVAL_SECONDS
from logger import get_logger


class RSSParser:
    def __init__(self) -> None:
        self.logger = get_logger()
        self.feeds = RSS_FEEDS
        self.poll_interval = RSS_POLL_INTERVAL_SECONDS
        self.timeout = REQUEST_TIMEOUT
        self.max_news = NEWS_MEMORY_SIZE

        self._lock = threading.Lock()
        self._seen_links = set()
        self._news: List[Dict[str, str]] = []

    def fetch_once(self) -> List[Dict[str, str]]:
        fresh_news: List[Dict[str, str]] = []
        for feed in self.feeds:
            try:
                resp = requests.get(feed, timeout=self.timeout)
                resp.raise_for_status()
                items = self._parse_feed(resp.text)
                for item in items:
                    if self._add_if_new(item):
                        fresh_news.append(item)
            except Exception as exc:
                self.logger.error("RSS error for %s: %s", feed, exc)
        return fresh_news

    def _parse_feed(self, xml_text: str) -> List[Dict[str, str]]:
        root = ET.fromstring(xml_text)
        parsed: List[Dict[str, str]] = []
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            description = (item.findtext("description") or "").strip()
            link = (item.findtext("link") or "").strip()
            if link and title:
                parsed.append({"title": title, "description": description, "link": link})
        return parsed

    def _add_if_new(self, item: Dict[str, str]) -> bool:
        link = item["link"]
        with self._lock:
            if link in self._seen_links:
                return False
            self._seen_links.add(link)
            self._news.insert(0, item)
            if len(self._news) > self.max_news:
                removed = self._news.pop()
                self._seen_links.discard(removed["link"])
            return True

    def latest(self) -> Optional[Dict[str, str]]:
        with self._lock:
            return self._news[0] if self._news else None

    def all_news(self) -> List[Dict[str, str]]:
        with self._lock:
            return list(self._news)

    def run_polling(self, stop_event: threading.Event) -> None:
        self.logger.info("RSS polling started")
        while not stop_event.is_set():
            fresh = self.fetch_once()
            if fresh:
                self.logger.info("Fetched %s fresh news items", len(fresh))
            stop_event.wait(self.poll_interval)
        self.logger.info("RSS polling stopped")

import random
import threading
import time
from datetime import datetime
from typing import Dict, List, Optional

from ai_generator import AIGenerator
from config import SCHEDULED_TIMES, WARMUP_INTERVAL_SECONDS
from logger import get_logger


class SchedulerService:
    def __init__(self, rss_parser, account_manager, twitter_client) -> None:
        self.logger = get_logger()
        self.rss_parser = rss_parser
        self.account_manager = account_manager
        self.twitter_client = twitter_client
        self.ai_generator = AIGenerator()

        self.stop_event = threading.Event()
        self._threads: List[threading.Thread] = []
        self._queue_by_user: Dict[str, List[str]] = {}
        self._queue_lock = threading.Lock()

        self.last_posts: List[Dict[str, str]] = []
        self.errors: List[str] = []
        self._posted_links = set()

    def start(self) -> None:
        if self._threads:
            return
        self.stop_event.clear()

        self._threads.append(
            threading.Thread(target=self.rss_parser.run_polling, args=(self.stop_event,), daemon=True, name="rss-poller")
        )
        self._threads.append(
            threading.Thread(target=self._schedule_loop, daemon=True, name="scheduler-loop")
        )
        self._threads.append(
            threading.Thread(target=self._warmup_loop, daemon=True, name="warmup-loop")
        )

        for acc in self.account_manager.all_accounts():
            username = acc.get("username")
            if username:
                self._queue_by_user[username] = []
                self._threads.append(
                    threading.Thread(target=self._account_worker, args=(username,), daemon=True, name=f"acc-{username}")
                )

        for t in self._threads:
            t.start()
        self.logger.info("Scheduler started")

    def stop(self) -> None:
        self.stop_event.set()
        for t in self._threads:
            t.join(timeout=1)
        self._threads = []
        self.logger.info("Scheduler stopped")

    def enqueue_manual_post(self, text: str) -> None:
        account = self.account_manager.get_account()
        if not account:
            return
        with self._queue_lock:
            self._queue_by_user.setdefault(account["username"], []).append(text)

    def _schedule_loop(self) -> None:
        while not self.stop_event.is_set():
            now = datetime.now().strftime("%H:%M")
            if now in SCHEDULED_TIMES:
                self._dispatch_news_post()
                time.sleep(60)
            time.sleep(5)

    def _warmup_loop(self) -> None:
        messages = [
            "Bitcoin market sentiment looks mixed today.",
            "Watching crypto liquidity and macro signals closely.",
            "Staying risk-aware while tracking altcoin momentum.",
        ]
        while not self.stop_event.is_set():
            for acc in self.account_manager.all_accounts():
                if acc.get("status") == "new" and acc.get("active"):
                    msg = random.choice(messages)
                    with self._queue_lock:
                        self._queue_by_user.setdefault(acc["username"], []).append(msg)
            self.stop_event.wait(WARMUP_INTERVAL_SECONDS)

    def _dispatch_news_post(self) -> None:
        news = self._pick_fresh_news()
        if not news:
            return

        src_text = f"{news['title']} {news['description']}"
        tweet = self.ai_generator.generate_tweet(src_text)

        account = self.account_manager.get_account()
        if not account:
            return
        with self._queue_lock:
            self._queue_by_user.setdefault(account["username"], []).append(tweet)

    def _pick_fresh_news(self) -> Optional[Dict[str, str]]:
        for item in self.rss_parser.all_news():
            link = item.get("link")
            if link and link not in self._posted_links:
                self._posted_links.add(link)
                return item
        return None

    def _account_worker(self, username: str) -> None:
        while not self.stop_event.is_set():
            post_text = None
            with self._queue_lock:
                queue = self._queue_by_user.get(username, [])
                if queue:
                    post_text = queue.pop(0)

            if not post_text:
                time.sleep(1)
                continue

            account = self.account_manager.account_by_username(username)
            if not account:
                continue

            post_with_suffix = f"{post_text} #{random.randint(1000, 9999)}"
            if self.stop_event.wait(random.randint(30, 120)):
                break
            ok = self.twitter_client.post_tweet(account, post_with_suffix)
            if ok:
                self.account_manager.increment_post(username)
                self.last_posts.insert(
                    0,
                    {"username": username, "text": post_with_suffix, "ts": datetime.now().isoformat(timespec="seconds")},
                )
                self.last_posts = self.last_posts[:50]
            else:
                err = f"post failed for {username}"
                self.account_manager.set_error(username, err)
                self.errors.insert(0, f"{datetime.now().isoformat(timespec='seconds')} {err}")
                self.errors = self.errors[:100]

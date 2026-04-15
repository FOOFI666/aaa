import threading
import random
from datetime import date
from typing import Dict, List, Optional

from config import ACCOUNTS, POST_LIMITS


class AccountManager:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._accounts: List[Dict] = []
        for account in ACCOUNTS:
            obj = dict(account)
            obj.setdefault("active", True)
            obj.setdefault("status", "new")
            obj.setdefault("posts_today", 0)
            obj.setdefault("last_post_date", str(date.today()))
            obj.setdefault("last_error", "")
            self._accounts.append(obj)

    def all_accounts(self) -> List[Dict]:
        with self._lock:
            return [dict(acc) for acc in self._accounts]

    def available_accounts(self) -> List[Dict]:
        with self._lock:
            today = str(date.today())
            available: List[Dict] = []
            for acc in self._accounts:
                self._maybe_reset_counter(acc, today)
                if not acc.get("active"):
                    continue
                if acc.get("status") == "banned":
                    continue
                limit = self._daily_limit(acc)
                if acc.get("posts_today", 0) < limit:
                    available.append(dict(acc))
            return available

    def get_account(self) -> Optional[Dict]:
        available = self.available_accounts()
        if not available:
            return None
        return random.choice(available)

    def increment_post(self, username: str) -> None:
        with self._lock:
            for acc in self._accounts:
                if acc.get("username") == username:
                    today = str(date.today())
                    self._maybe_reset_counter(acc, today)
                    acc["posts_today"] = acc.get("posts_today", 0) + 1
                    break

    def set_error(self, username: str, error_text: str) -> None:
        with self._lock:
            for acc in self._accounts:
                if acc.get("username") == username:
                    acc["last_error"] = error_text
                    break

    def _daily_limit(self, acc: Dict) -> int:
        status = acc.get("status", "new")
        if status == "warmed":
            return POST_LIMITS["warmed"]
        return POST_LIMITS["new"]

    @staticmethod
    def _maybe_reset_counter(acc: Dict, today: str) -> None:
        if acc.get("last_post_date") != today:
            acc["last_post_date"] = today
            acc["posts_today"] = 0

    def mark_active(self, username: str, active: bool) -> bool:
        with self._lock:
            for acc in self._accounts:
                if acc.get("username") == username:
                    acc["active"] = active
                    return True
        return False

    def account_by_username(self, username: str) -> Optional[Dict]:
        with self._lock:
            for acc in self._accounts:
                if acc.get("username") == username:
                    return dict(acc)
        return None

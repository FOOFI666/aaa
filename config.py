import os

SECRET_KEY = os.getenv("SECRET_KEY", "change-me")
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin")

RSS_FEEDS = [
    "https://cointelegraph.com/rss",
    "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "https://bitcoinmagazine.com/.rss/full/",
]

AI_KEYS = {
    "xai": [k.strip() for k in os.getenv("XAI_KEYS", "").split(",") if k.strip()],
    "groq": [k.strip() for k in os.getenv("GROQ_KEYS", "").split(",") if k.strip()],
    "deepseek": [k.strip() for k in os.getenv("DEEPSEEK_KEYS", "").split(",") if k.strip()],
}

# Example account format:
# {
#   "username": "acc1",
#   "api_key": "...",
#   "api_secret": "...",
#   "access_token": "...",
#   "access_token_secret": "...",
#   "proxy": "http://user:pass@ip:port",
#   "status": "new",
#   "active": True
# }
ACCOUNTS = []
TEST_MODE = os.getenv("TEST_MODE", "true").lower() in {"1", "true", "yes", "on"}

POST_LIMITS = {
    "new": 4,
    "warmed": 8,
}

RSS_POLL_INTERVAL_SECONDS = int(os.getenv("RSS_POLL_INTERVAL_SECONDS", "180"))
NEWS_MEMORY_SIZE = int(os.getenv("NEWS_MEMORY_SIZE", "200"))
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "12"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
SCHEDULED_TIMES = ["00:30", "06:00", "12:00", "18:00"]
WARMUP_INTERVAL_SECONDS = int(os.getenv("WARMUP_INTERVAL_SECONDS", "7200"))

"""Plain-Python logic for the demo bot (no Discord needed), so it can be tested on its own."""
import json
import os
import re
import time

# 1️⃣ 2️⃣ 3️⃣ 4️⃣ (digit + variation selector + keycap: Discord rejects the keycap without the selector)
NUMBER_EMOJIS = [f"{n}\uFE0F\u20E3" for n in "1234"]
MAX_REMINDER_SECONDS = 24 * 3600


def load_env(path=".env"):
    """Reads KEY=value lines from a .env file into os.environ (values already set are kept)."""
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def env_id(name):
    """A Discord ID from the environment, or None if it is missing or not a number."""
    value = os.environ.get(name, "").strip()
    return int(value) if value.isdigit() else None


def parse_duration(text):
    """'90s', '10m', '2h', '1h30m' -> seconds. Returns None if it can't be read or is over 24 hours."""
    text = text.strip().lower().replace(" ", "")
    if not re.fullmatch(r"(\d+[smh])+", text):
        return None
    total = 0
    for amount, unit in re.findall(r"(\d+)([smh])", text):
        total += int(amount) * {"s": 1, "m": 60, "h": 3600}[unit]
    if total <= 0 or total > MAX_REMINDER_SECONDS:
        return None
    return total


def poll_options(raw):
    """'Pizza, Tacos | Burgers' -> ['Pizza', 'Tacos', 'Burgers'] (2 to 4 options) or None."""
    parts = [p.strip() for p in re.split(r"[,|]", raw) if p.strip()]
    if not 2 <= len(parts) <= len(NUMBER_EMOJIS):
        return None
    return parts


def ticket_channel_name(username):
    """A safe channel name such as 'ticket-wyatt-b' (Discord channel names are lowercase, no spaces)."""
    slug = re.sub(r"[^a-z0-9-]+", "-", username.lower()).strip("-")[:80] or "user"
    return f"ticket-{slug}"


class WarnStore:
    """Warnings saved to a small JSON file: {guild_id: {user_id: [{"reason", "by", "at"}]}}."""

    def __init__(self, path="warnings.json"):
        self.path = path
        try:
            with open(path) as f:
                self.data = json.load(f)
        except (OSError, ValueError):
            self.data = {}

    def add(self, guild_id, user_id, reason, by_id, now=None):
        entry = {"reason": reason, "by": str(by_id), "at": int(now or time.time())}
        self.data.setdefault(str(guild_id), {}).setdefault(str(user_id), []).append(entry)
        self._save()
        return len(self.data[str(guild_id)][str(user_id)])

    def list(self, guild_id, user_id):
        return list(self.data.get(str(guild_id), {}).get(str(user_id), []))

    def clear(self, guild_id, user_id):
        removed = len(self.list(guild_id, user_id))
        self.data.get(str(guild_id), {}).pop(str(user_id), None)
        self._save()
        return removed

    def _save(self):
        tmp = self.path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(self.data, f, indent=1)
        os.replace(tmp, self.path)

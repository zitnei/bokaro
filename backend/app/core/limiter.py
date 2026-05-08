"""Rate limiter wrappers (slowapi)."""

from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import settings


limiter = Limiter(key_func=get_remote_address, default_limits=[settings.RATE_LIMIT_READ])

auth_limit = limiter.limit(settings.RATE_LIMIT_AUTH)
write_limit = limiter.limit(settings.RATE_LIMIT_WRITE)
read_limit = limiter.limit(settings.RATE_LIMIT_READ)

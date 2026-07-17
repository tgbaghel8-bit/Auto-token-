import time
from collections import defaultdict, deque
from config import RATE_LIMIT_PER_MINUTE

class RateLimiter:
    def __init__(self):
        # user_id -> deque of timestamps (epoch)
        self.timestamps = defaultdict(deque)

    def allow(self, user_id: int) -> bool:
        now = time.time()
        window = 60.0
        dq = self.timestamps[user_id]
        # Remove timestamps older than window
        while dq and dq[0] < now - window:
            dq.popleft()
        if len(dq) < RATE_LIMIT_PER_MINUTE:
            dq.append(now)
            return True
        return False

rate_limiter = RateLimiter()
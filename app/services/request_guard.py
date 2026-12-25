import math
import threading
import time
import os
from collections import deque


RATE_WINDOW_SECONDS = 60

PER_IP_REQUEST_LIMIT = 10

GLOBAL_REQUEST_LIMIT = 30

MAX_CONCURRENT_REQUESTS = int(
    os.getenv("AI_MAX_CONCURRENT_REQUESTS", "2")
)

MAX_REQUEST_BODY_BYTES = 16 * 1024


class RequestGuard:

    def __init__(
        self,
        per_ip_limit=PER_IP_REQUEST_LIMIT,
        global_limit=GLOBAL_REQUEST_LIMIT,
        max_concurrent=MAX_CONCURRENT_REQUESTS,
        window_seconds=RATE_WINDOW_SECONDS
    ):

        if min(
            per_ip_limit,
            global_limit,
            max_concurrent,
            window_seconds
        ) <= 0:

            raise ValueError(
                "Request guard limits must be positive."
            )

        self.per_ip_limit = per_ip_limit

        self.global_limit = global_limit

        self.max_concurrent = max_concurrent

        self.window_seconds = window_seconds

        self.ip_requests = {}

        self.global_requests = deque()

        self.active_requests = 0

        self.lock = threading.Lock()


    def remove_expired(self, now):

        cutoff = now - self.window_seconds

        while (
            self.global_requests
            and self.global_requests[0] <= cutoff
        ):

            self.global_requests.popleft()

        expired_clients = []

        for client_ip, timestamps in (
            self.ip_requests.items()
        ):

            while (
                timestamps
                and timestamps[0] <= cutoff
            ):

                timestamps.popleft()

            if not timestamps:

                expired_clients.append(client_ip)

        for client_ip in expired_clients:

            del self.ip_requests[client_ip]


    def retry_after(self, timestamps, now):

        remaining = (
            timestamps[0]
            + self.window_seconds
            - now
        )

        return max(
            1,
            math.ceil(remaining)
        )


    def acquire(self, client_ip):

        with self.lock:

            now = time.monotonic()

            self.remove_expired(now)

            timestamps = self.ip_requests.get(
                client_ip
            )

            # Check per-client request limits.

            if (
                timestamps is not None
                and len(timestamps) >= self.per_ip_limit
            ):

                return {
                    "allowed": False,
                    "status_code": 429,
                    "message": (
                        "Too many AI requests. "
                        "Please try again shortly."
                    ),
                    "retry_after": self.retry_after(
                        timestamps,
                        now
                    )
                }

            # Check global request limits.

            if (
                len(self.global_requests)
                >= self.global_limit
            ):

                return {
                    "allowed": False,
                    "status_code": 429,
                    "message": (
                        "The AI Analyst has reached "
                        "its temporary request limit."
                    ),
                    "retry_after": self.retry_after(
                        self.global_requests,
                        now
                    )
                }

            # Prevent too many simultaneous requests.

            if (
                self.active_requests
                >= self.max_concurrent
            ):

                return {
                    "allowed": False,
                    "status_code": 503,
                    "message": (
                        "The AI Analyst is busy. "
                        "Please try again shortly."
                    ),
                    "retry_after": 5
                }

            # Register the accepted request.

            if timestamps is None:

                timestamps = deque()

                self.ip_requests[client_ip] = (
                    timestamps
                )

            timestamps.append(now)

            self.global_requests.append(now)

            self.active_requests += 1

            return {
                "allowed": True,
                "status_code": 200,
                "message": "",
                "retry_after": 0
            }


    def release(self):

        with self.lock:

            if self.active_requests > 0:

                self.active_requests -= 1


request_guard = RequestGuard()

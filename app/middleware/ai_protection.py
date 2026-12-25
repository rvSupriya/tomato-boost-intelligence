import json

from app.services.request_guard import (
    request_guard,
    MAX_REQUEST_BODY_BYTES
)


PROTECTED_PATHS = {
    "/api/ask",
    "/api/ask/details"
}


class AIProtectionMiddleware:

    def __init__(self, app, guard=None):

        self.app = app

        self.guard = (
            guard
            if guard is not None
            else request_guard
        )


    async def reject(
        self,
        send,
        status_code,
        message,
        retry_after=None
    ):

        body = json.dumps({
            "detail": message
        }).encode("utf-8")

        headers = [
            (
                b"content-type",
                b"application/json"
            ),
            (
                b"content-length",
                str(len(body)).encode("ascii")
            ),
            (
                b"cache-control",
                b"no-store"
            )
        ]

        if retry_after is not None:

            headers.append((
                b"retry-after",
                str(retry_after).encode("ascii")
            ))

        await send({
            "type": "http.response.start",
            "status": status_code,
            "headers": headers
        })

        await send({
            "type": "http.response.body",
            "body": body
        })


    async def __call__(
        self,
        scope,
        receive,
        send
    ):

        # Protect only the AI POST endpoints.

        if (
            scope["type"] != "http"
            or scope.get("method") != "POST"
            or scope.get("path", "").rstrip("/")
                not in PROTECTED_PATHS
        ):

            await self.app(
                scope,
                receive,
                send
            )

            return

        headers = dict(
            scope.get("headers", [])
        )

        content_length = headers.get(
            b"content-length"
        )

        # Reject oversized declared bodies early.

        if content_length is not None:

            try:

                declared_size = int(
                    content_length
                )

                if declared_size < 0:

                    raise ValueError()

            except ValueError:

                await self.reject(
                    send,
                    400,
                    "Invalid Content-Length header."
                )

                return

            if (
                declared_size
                > MAX_REQUEST_BODY_BYTES
            ):

                await self.reject(
                    send,
                    413,
                    "Request body is too large."
                )

                return

        # Use the server-provided client address.
        # Do not trust arbitrary forwarding headers.

        client = scope.get("client")

        client_ip = (
            client[0]
            if client
            else "unknown"
        )

        decision = self.guard.acquire(
            client_ip
        )

        if not decision["allowed"]:

            await self.reject(
                send,
                decision["status_code"],
                decision["message"],
                decision["retry_after"]
            )

            return

        try:

            # Enforce the actual body size, even
            # without a Content-Length header.

            chunks = []

            total_size = 0

            while True:

                message = await receive()

                if (
                    message["type"]
                    == "http.disconnect"
                ):

                    return

                if (
                    message["type"]
                    != "http.request"
                ):

                    continue

                chunk = message.get(
                    "body",
                    b""
                )

                total_size += len(chunk)

                if (
                    total_size
                    > MAX_REQUEST_BODY_BYTES
                ):

                    await self.reject(
                        send,
                        413,
                        "Request body is too large."
                    )

                    return

                chunks.append(chunk)

                if not message.get(
                    "more_body",
                    False
                ):

                    break

            body = b"".join(chunks)

            body_delivered = False

            # Replay the validated request body
            # to the downstream FastAPI app.

            async def replay_receive():

                nonlocal body_delivered

                if not body_delivered:

                    body_delivered = True

                    return {
                        "type": "http.request",
                        "body": body,
                        "more_body": False
                    }

                return await receive()

            await self.app(
                scope,
                replay_receive,
                send
            )

        finally:

            # Always release the concurrency slot,
            # including when an exception occurs.

            self.guard.release()

"""Authentication middleware (stub).

Reads the Authorization header, decodes the JWT, and attaches the
user payload to request.state. Skips auth for public paths like
/health, /live, /ready, /auth/*, /docs, and /openapi.json.

This is a functional stub — it validates tokens but does not enforce
role-based permissions. Role enforcement is planned for Phase 10.
"""

from fastapi import Request, Response
from jose import JWTError, jwt
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings

# Paths that do not require authentication
PUBLIC_PATHS = {
    "/",
    "/health",
    "/live",
    "/ready",
    "/auth/register",
    "/auth/login",
    "/docs",
    "/redoc",
    "/openapi.json",
}


class AuthMiddleware(BaseHTTPMiddleware):
    """JWT authentication middleware.

    For every incoming request:
    1. If the path is in PUBLIC_PATHS, skip auth and proceed.
    2. Otherwise, extract the Bearer token from the Authorization header.
    3. Decode the JWT and attach the payload to request.state.user.
    4. If the token is missing or invalid, return 401.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        """Process the request through the auth middleware.

        Args:
            request: The incoming HTTP request.
            call_next: The next middleware or route handler.

        Returns:
            The HTTP response, either from the route handler or a 401 error.
        """
        # Browsers send an unauthenticated CORS preflight before requests that
        # include the Authorization header. Let CORSMiddleware answer it.
        if request.method == "OPTIONS":
            return await call_next(request)

        # Skip auth for public paths
        if request.url.path in PUBLIC_PATHS:
            return await call_next(request)

        # Also skip auth for paths starting with public prefixes
        if request.url.path.startswith("/auth/"):
            return await call_next(request)

        # Extract token
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return Response(
                content='{"detail": "Missing authentication token"}',
                status_code=401,
                media_type="application/json",
            )

        token = auth_header.split(" ", 1)[1]

        try:
            payload = jwt.decode(
                token,
                settings.secret_key,
                algorithms=[settings.algorithm],
            )
            request.state.user = payload
        except JWTError:
            return Response(
                content='{"detail": "Invalid or expired token"}',
                status_code=401,
                media_type="application/json",
            )

        return await call_next(request)

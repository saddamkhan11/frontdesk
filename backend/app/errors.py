"""Our own error types.

WHY: the service functions are used by BOTH the REST API and the AI agent.
They raise these plain Python errors; the API turns them into HTTP status
codes (see main.py) and the agent turns them into a message the LLM can read.
"""


class AppError(Exception):
    status_code = 400


class BadRequest(AppError):
    status_code = 400


class PermissionDenied(AppError):
    status_code = 403


class NotFound(AppError):
    status_code = 404

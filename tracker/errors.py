class AppError(Exception):
    """A refusal with a message that is safe to show to the person who asked."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status
        self.message = message


def bad_request(message):
    return AppError(400, message)


def unauthorized(message):
    return AppError(401, message)


def forbidden(message):
    return AppError(403, message)


def not_found(message):
    return AppError(404, message)


def conflict(message):
    return AppError(409, message)

from fastapi import HTTPException, status


class AppException(HTTPException):
    """Base exception cho toàn bộ ứng dụng.

    Kế thừa HTTPException để FastAPI tự xử lý, không cần đăng ký handler riêng.
    Thêm error_code để client phân biệt loại lỗi một cách programmatic.
    """

    def __init__(
        self,
        message: str,
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_code: str = "INTERNAL_ERROR",
    ) -> None:
        super().__init__(
            status_code=status_code,
            detail={"error_code": error_code, "message": message},
        )


class NotFoundError(AppException):
    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message, status.HTTP_404_NOT_FOUND, "NOT_FOUND")


class UnauthorizedError(AppException):
    def __init__(self, message: str = "Unauthorized") -> None:
        super().__init__(message, status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED")


class ForbiddenError(AppException):
    def __init__(self, message: str = "Forbidden") -> None:
        super().__init__(message, status.HTTP_403_FORBIDDEN, "FORBIDDEN")


class ConflictError(AppException):
    def __init__(self, message: str = "Resource already exists") -> None:
        super().__init__(message, status.HTTP_409_CONFLICT, "CONFLICT")


class BadRequestError(AppException):
    def __init__(self, message: str = "Bad request") -> None:
        super().__init__(message, status.HTTP_400_BAD_REQUEST, "BAD_REQUEST")

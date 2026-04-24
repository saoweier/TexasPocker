from fastapi import HTTPException


class AppException(HTTPException):
    def __init__(self, code: str, message: str, status_code: int = 400):
        self.code = code
        self.detail = {"code": code, "message": message}
        super().__init__(status_code=status_code, detail=self.detail)


class AuthException(AppException):
    def __init__(self, message: str = "Authentication failed"):
        super().__init__("AUTH_40101", message, 401)


class RoomException(AppException):
    def __init__(self, code: str, message: str):
        super().__init__(code, message, 400)


class ValidationException(AppException):
    def __init__(self, message: str):
        super().__init__("VALIDATION_40001", message, 400)

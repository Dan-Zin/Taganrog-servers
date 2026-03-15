from fastapi import HTTPException, status


class InitiativeNotFoundException(HTTPException):
    def __init__(self, initiative_id: int):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Initiative with id {initiative_id} not found"
        )


class InvalidStatusException(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be RED, YELLOW, or GREEN"
        )


class InvalidInitiativeDataException(HTTPException):
    def __init__(self, detail: str):
        super().__init__(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=detail
        )
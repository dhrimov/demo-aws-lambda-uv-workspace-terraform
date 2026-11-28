from typing import Any, Self

from pydantic import BaseModel, ValidationError


class ToolResponse(BaseModel):
    """The response shape every tool Lambda returns."""

    ok: bool
    data: dict[str, Any] | None = None
    errors: list[str] = []

    @classmethod
    def success(cls, data: dict[str, Any]) -> Self:
        return cls(ok=True, data=data)

    @classmethod
    def from_validation_error(cls, exc: ValidationError) -> Self:
        errors = [
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors()
        ]
        return cls(ok=False, errors=errors)

import pytest
from pydantic import BaseModel, Field, ValidationError

from common.response import ToolResponse


class Request(BaseModel):
    name: str = Field(min_length=1)
    count: int = Field(ge=1)


def test_success_wraps_data():
    response = ToolResponse.success({"answer": 42})

    assert response.model_dump() == {"ok": True, "data": {"answer": 42}, "errors": []}


def test_from_validation_error_formats_each_error_as_loc_and_msg():
    with pytest.raises(ValidationError) as exc_info:
        Request.model_validate({"name": "", "count": 0})

    response = ToolResponse.from_validation_error(exc_info.value)

    assert response.model_dump() == {
        "ok": False,
        "data": None,
        "errors": [
            "name: String should have at least 1 character",
            "count: Input should be greater than or equal to 1",
        ],
    }

from datetime import timedelta
from typing import Any

import humanize
from aws_lambda_powertools.utilities.typing import LambdaContext
from pydantic import BaseModel, Field, ValidationError

from common.logging import get_logger
from common.response import ToolResponse

logger = get_logger()


class GetFunctionSummaryRequest(BaseModel):
    function_name: str = Field(min_length=1)


def get_function_summary(request: GetFunctionSummaryRequest) -> dict[str, Any]:
    # Fixed values instead of a real Lambda API call - the demo is about
    # packaging, not about the tool itself.
    return {
        "function_name": request.function_name,
        "runtime": "python3.13",
        "architecture": "arm64",
        "memory": humanize.naturalsize(128 * 1024 * 1024, binary=True),
        "last_modified": humanize.naturaltime(timedelta(days=3)),
    }


# The event is the tool arguments, as an AgentCore Gateway Lambda target gets them.
@logger.inject_lambda_context
def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    try:
        request = GetFunctionSummaryRequest.model_validate(event)
    except ValidationError as exc:
        logger.info("Invalid get_function_summary request", extra={"error_count": exc.error_count()})
        return ToolResponse.from_validation_error(exc).model_dump()

    data = get_function_summary(request)
    logger.info("Got function summary", extra={"function_name": request.function_name})
    return ToolResponse.success(data).model_dump()

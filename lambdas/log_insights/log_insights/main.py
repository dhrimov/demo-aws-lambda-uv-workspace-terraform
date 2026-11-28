from typing import Any

from aws_lambda_powertools.utilities.typing import LambdaContext
from pydantic import BaseModel, Field, ValidationError

from common.logging import get_logger
from common.response import ToolResponse

logger = get_logger()


class SearchLogsRequest(BaseModel):
    log_group: str = Field(min_length=1)
    query: str = Field(min_length=1)
    since_minutes: int = Field(default=60, ge=1, le=1440)
    limit: int = Field(default=20, ge=1, le=100)


def search_logs(request: SearchLogsRequest) -> dict[str, Any]:
    # Fixed lines instead of a real CloudWatch Logs query - the demo is about
    # packaging, not about the tool itself.
    lines = [
        f"2026-11-26T10:00:00Z {request.query} payment failed: card declined",
        f"2026-11-26T10:05:00Z {request.query} timeout calling inventory service",
        f"2026-11-26T10:10:00Z {request.query} retry limit reached for order 42",
    ]
    return {
        "log_group": request.log_group,
        "query": request.query,
        "since_minutes": request.since_minutes,
        "limit": request.limit,
        "lines": lines[: request.limit],
    }


# The event is the tool arguments, as an AgentCore Gateway Lambda target gets them.
@logger.inject_lambda_context
def handler(event: dict[str, Any], context: LambdaContext) -> dict[str, Any]:
    try:
        request = SearchLogsRequest.model_validate(event)
    except ValidationError as exc:
        logger.info("Invalid search_logs request", extra={"error_count": exc.error_count()})
        return ToolResponse.from_validation_error(exc).model_dump()

    data = search_logs(request)
    logger.info("Searched logs", extra={"log_group": request.log_group, "line_count": len(data["lines"])})
    return ToolResponse.success(data).model_dump()

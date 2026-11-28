from dataclasses import dataclass

from log_insights.main import handler


@dataclass
class FakeLambdaContext:
    function_name: str = "log-insights"
    memory_limit_in_mb: int = 128
    invoked_function_arn: str = "arn:aws:lambda:eu-central-1:123456789012:function:log-insights"
    aws_request_id: str = "00000000-0000-0000-0000-000000000000"


def test_search_logs_coerces_since_minutes_and_defaults_limit():
    event = {"log_group": "/aws/lambda/x", "query": "ERROR", "since_minutes": "30"}

    response = handler(event, FakeLambdaContext())

    assert response["ok"] is True
    assert response["errors"] == []
    assert response["data"]["log_group"] == "/aws/lambda/x"
    assert response["data"]["since_minutes"] == 30
    assert response["data"]["limit"] == 20
    assert response["data"]["lines"]
    assert all("ERROR" in line for line in response["data"]["lines"])


def test_search_logs_rejects_since_minutes_below_one():
    event = {"log_group": "/aws/lambda/x", "query": "ERROR", "since_minutes": 0}

    response = handler(event, FakeLambdaContext())

    assert response == {
        "ok": False,
        "data": None,
        "errors": ["since_minutes: Input should be greater than or equal to 1"],
    }

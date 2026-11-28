from dataclasses import dataclass

from lambda_insights.main import handler


@dataclass
class FakeLambdaContext:
    function_name: str = "lambda-insights"
    memory_limit_in_mb: int = 128
    invoked_function_arn: str = "arn:aws:lambda:eu-central-1:123456789012:function:lambda-insights"
    aws_request_id: str = "00000000-0000-0000-0000-000000000000"


def test_get_function_summary_formats_memory_and_age_for_humans():
    response = handler({"function_name": "demo"}, FakeLambdaContext())

    assert response["ok"] is True
    assert response["errors"] == []
    assert response["data"]["function_name"] == "demo"
    assert response["data"]["memory"] == "128.0 MiB"
    assert response["data"]["last_modified"].endswith(" ago")


def test_get_function_summary_rejects_empty_function_name():
    response = handler({"function_name": ""}, FakeLambdaContext())

    assert response == {
        "ok": False,
        "data": None,
        "errors": ["function_name: String should have at least 1 character"],
    }

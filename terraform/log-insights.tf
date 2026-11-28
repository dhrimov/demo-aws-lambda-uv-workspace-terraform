module "log_insights" {
  source  = "moritzzimmer/lambda/aws"
  version = "8.6.0"

  filename         = "log_insights.zip"
  function_name    = "log-insights"
  handler          = "log_insights.main.handler"
  runtime          = "python3.13"
  source_code_hash = filebase64sha256("${path.module}/log_insights.zip")

  architectures = ["arm64"]

  environment = {
    variables = {
      POWERTOOLS_SERVICE_NAME = "log-insights"
      POWERTOOLS_LOG_LEVEL    = "INFO"
    }
  }
}

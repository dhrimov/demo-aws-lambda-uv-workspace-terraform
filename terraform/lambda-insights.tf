module "lambda_insights" {
  source  = "moritzzimmer/lambda/aws"
  version = "8.6.0"

  filename         = "lambda_insights.zip"
  function_name    = "lambda-insights"
  handler          = "lambda_insights.main.handler"
  runtime          = "python3.13"
  source_code_hash = filebase64sha256("${path.module}/lambda_insights.zip")

  architectures = ["arm64"]

  environment = {
    variables = {
      POWERTOOLS_SERVICE_NAME = "lambda-insights"
      POWERTOOLS_LOG_LEVEL    = "INFO"
    }
  }
}

from aws_lambda_powertools import Logger


def get_logger() -> Logger:
    """A Powertools logger. The service name comes from POWERTOOLS_SERVICE_NAME."""
    return Logger()

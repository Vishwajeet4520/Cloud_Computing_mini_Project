"""Cloud integration layer (Floci Boto3 clients and local simulation fallback)."""

from .aws_client import check_floci_available, create_boto3_client
from .s3_client import S3Gateway
from .sqs_client import SQSGateway, SQSMetrics

__all__ = [
    "S3Gateway",
    "SQSGateway",
    "SQSMetrics",
    "check_floci_available",
    "create_boto3_client",
]

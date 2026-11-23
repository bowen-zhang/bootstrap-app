import boto3
import os
from pathlib import Path
from protos import settings_pb
from third_party.bootstrap_utils import metric_utils, config_utils


_DEFAULT_SETTINGS_FILE = os.getenv("SETTINGS_FILE", "settings.yaml")
_DEFAULT_SETTINGS_PATH = Path(__file__).parent.parent / "runtime" / "config" / _DEFAULT_SETTINGS_FILE

print(f"Loading settings from {_DEFAULT_SETTINGS_PATH}...")
settings = config_utils.YamlLoader(settings_pb.Settings).load(_DEFAULT_SETTINGS_PATH)

def is_dev():
    return settings.env == settings_pb.Environment.DEV

def is_prod():
    return settings.env == settings_pb.Environment.PROD

def get_aws_client(service: str):
    assert(settings.aws_settings)
    return boto3.client(
        service,
        endpoint_url=settings.aws_settings.endpoint_url or None,
        aws_access_key_id=settings.aws_settings.access_key_id or None,
        aws_secret_access_key=settings.aws_settings.secret_access_key or None,
        region_name=settings.aws_settings.region,
    )

match settings.observability:
    case settings_pb.Observability.AWS:
        metric_builder = metric_utils.MetricBuilder(metric_utils.CloudWatchMetricWriter(settings.project_name))
    case settings_pb.Observability.LOCAL:
        metric_builder = metric_utils.MetricBuilder(metric_utils.ConsoleMetricWriter(settings.project_name))
    case _:
        raise ValueError(f"Unsupported observability setting: {settings.observability}")

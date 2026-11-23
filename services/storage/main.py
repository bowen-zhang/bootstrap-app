import boto3

from pathlib import Path
from protos import account_pb, storage_connect, storage_pb
from shared.common import get_aws_client, settings, is_dev
from third_party.bootstrap_utils import app_utils

BASE_DIR = Path(__file__).resolve().parents[2]

_DB_PATH = BASE_DIR / "runtime" / "db" / "storage.db"


def create_app() -> app_utils.ServerApp:
    from services.storage import sqlite_storage_service

    assert(settings.storage_service_settings)

    db_manager = sqlite_storage_service.ProtoSqliteManager(_DB_PATH)
    storage_service = sqlite_storage_service.SQLiteStorageService(db_manager)
    storage_service_app = storage_connect.StorageServiceASGIApplication(storage_service)

    app = app_utils.ServerApp(
        apps=[ storage_service_app],
        descriptors=[storage_pb.desc()],
        dev=is_dev(),
    )

    return app


if __name__ == "__main__":
    assert(settings.storage_service_settings)
    app_utils.run_app(
        app_entry="main:create_app()",
        port=settings.storage_service_settings.port,
        dev=is_dev()
    )


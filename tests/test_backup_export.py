import sqlite3

from config.settings import Settings
from services.backup import BackupService
from services.export_service import ExportService


def test_backup_and_exports(database, service, synthetic_listings, tmp_path):
    settings = Settings(
        data_dir=tmp_path, exports_dir=tmp_path / "exports", logs_dir=tmp_path / "logs",
        database_url=database.url,
    )
    backup = BackupService(database.url, settings).create_backup()
    connection = sqlite3.connect(backup)
    try:
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("SELECT COUNT(*) FROM listings").fetchone()[0] == 30
    finally:
        connection.close()
    exports = ExportService(settings.exports_dir)
    assert exports.listings_csv(synthetic_listings).startswith(b"\xef\xbb\xbf")
    assert exports.listings_excel(synthetic_listings).startswith(b"PK")

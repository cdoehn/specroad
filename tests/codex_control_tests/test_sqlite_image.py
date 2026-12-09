"""Native SQLite round trips on hosts with and without the optional image APIs."""
from contextlib import closing
from pathlib import Path
import sqlite3

import pytest

from specroad_control import sqlite_image


class BackupOnlyConnection(sqlite3.Connection):
    serialize = None
    deserialize = None


def test_backup_only_image_preserves_committed_rows_and_closes_private_files(tmp_path, monkeypatch):
    with closing(sqlite3.connect(':memory:', factory=BackupOnlyConnection)) as source:
        source.execute('CREATE TABLE jobs (id INTEGER PRIMARY KEY, payload BLOB)')
        source.execute('INSERT INTO jobs VALUES (?, ?)', (7, b'\x00state'))
        source.commit()
        raw = sqlite_image.image_bytes(source, tmp_path)
        source.execute('DELETE FROM jobs')
        source.commit()
    assert not list(tmp_path.iterdir())

    monkeypatch.setattr(sqlite3, 'Connection', BackupOnlyConnection)
    with sqlite_image.open_image(raw) as snapshot:
        assert snapshot.execute('SELECT * FROM jobs').fetchall() == [(7, b'\x00state')]
        name = Path(snapshot.execute('PRAGMA database_list').fetchone()[2])
        assert name.parent == Path('/dev/shm') and not name.exists()
        with pytest.raises(sqlite3.OperationalError, match='readonly'):
            snapshot.execute('DELETE FROM jobs')
    with pytest.raises(sqlite3.ProgrammingError):
        snapshot.execute('SELECT 1')


def test_backup_only_monitor_refuses_disk_before_writing_history(monkeypatch):
    monkeypatch.setattr(sqlite3, 'Connection', BackupOnlyConnection)
    inspected = []

    def disk(stream):
        inspected.append(Path(stream.name))
        assert not inspected[0].read_bytes()
        return False

    monkeypatch.setattr(sqlite_image, '_ram_backed', disk)
    with pytest.raises(OSError, match='memory-backed'):
        with sqlite_image.open_image(b'private history'):
            pytest.fail('A disk-backed snapshot reached the reader')
    assert len(inspected) == 1 and not inspected[0].exists()

import sqlite3

import pytest
from backend import core
from database import seed
from database.upgrade import MIGRATIONS, upgrade


def test_upgrade_preserves_every_existing_row(tmp_path):
    db=sqlite3.connect(tmp_path/"ancienne.db")
    db.executescript(core.SCHEMA.read_text(encoding="utf8"))
    db.row_factory=sqlite3.Row
    seed.Seeder(db).run()
    tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    def content():
        return {t:[tuple(r) for r in db.execute(f'SELECT * FROM "{t}" ORDER BY rowid')] for t in tables}
    before=content()
    upgrade(db)
    upgrade(db)
    assert content()==before
    assert db.execute("PRAGMA user_version").fetchone()[0]==len(MIGRATIONS)
    assert db.execute("PRAGMA foreign_key_check").fetchall()==[]
    db.close()


def test_seed_refuses_existing_path_without_changing_bytes(tmp_path):
    p=tmp_path/"demo.db"
    p.write_bytes(b"preserve existing contents")
    before=p.read_bytes()
    with pytest.raises(FileExistsError):
        seed.seed(p)
    assert p.read_bytes()==before


def test_upgrade_v1_preserves_receipts_and_members(conn, as_user):
    from test_chungtu import save

    save(as_user("N1"), "0101", "CD0138")
    original = [tuple(row) for row in conn.execute("SELECT * FROM CHUNGTU")]
    members = [tuple(row) for row in conn.execute("SELECT * FROM CT_CHUNGTU")]
    conn.execute("DROP TABLE HOSO_DOT")
    conn.execute("PRAGMA user_version=1")
    conn.commit()
    upgrade(conn)
    assert [tuple(row) for row in conn.execute("SELECT * FROM CHUNGTU")] == original
    assert [tuple(row) for row in conn.execute("SELECT * FROM CT_CHUNGTU")] == members
    assert conn.execute("SELECT count(*) FROM HOSO_DOT").fetchone()[0] == 0
    assert not conn.execute("PRAGMA foreign_key_check").fetchall()


def test_wrong_file_not_created_or_replaced(tmp_path):
    p=tmp_path/"missing.db"
    with pytest.raises(sqlite3.OperationalError):
        core.connect(p)
    assert not p.exists()
    db=sqlite3.connect(p)
    db.execute("CREATE TABLE other(id INTEGER)")
    with pytest.raises(ValueError):
        upgrade(db)
    assert db.execute("PRAGMA user_version").fetchone()[0]==0
    db.close()

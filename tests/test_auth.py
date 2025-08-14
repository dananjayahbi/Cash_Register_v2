from src.db_manager import DBManager
from src.auth import ensure_default_admin, authenticate, hash_password


def test_default_admin_login(tmp_path):
    db = DBManager(str(tmp_path / 'test.db'))
    ensure_default_admin(db)
    assert authenticate(db, 'admin', 'admin')[1] == 'admin'
    # ensure hashing is deterministic
    assert hash_password('x') == hash_password('x')
    db.close()

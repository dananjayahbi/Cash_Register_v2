from src.db_manager import DBManager


def test_tables_exist(tmp_path):
    # Use a temp DB file to avoid touching real one
    db_path = tmp_path / "temp.db"
    db = DBManager(str(db_path))
    tables = set(db.list_tables())
    expected = {
        'users','categories','products','currencies','customers','sales_persons','payments',
        'units','tax_rates','sales','sale_items','promotions','audit_logs','invoices','referrals','suppliers'
    }
    assert expected.issubset(tables)
    db.close()

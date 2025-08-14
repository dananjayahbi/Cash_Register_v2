def test_import_main():
    import importlib
    m = importlib.import_module('src.main')
    assert hasattr(m, 'AppWindow')

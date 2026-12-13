def pytest_configure(config):
    config.addinivalue_line("markers", "inspect: requires the optional Inspect AI dependency")

import pytest
from app.services.market_cache import clear_market_cache

@pytest.fixture(autouse=True)
def isolate_cache():
    clear_market_cache()
    yield
    clear_market_cache()

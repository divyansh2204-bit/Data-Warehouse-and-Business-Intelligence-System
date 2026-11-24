import pandas as pd

from agmarknet_dw.export import export_csv
from conftest import requires_db

pytestmark = requires_db


def test_export_star_schema_csv(loaded_db, tmp_path):
    counts = export_csv(loaded_db["engine"], tmp_path)
    fact = pd.read_csv(tmp_path / "dw__fact_market_prices.csv")
    assert len(fact) == counts["dw.fact_market_prices"] == 16
    assert {"date_key", "market_id", "commodity_id", "variety_id", "grade_id", "modal_price"} <= set(fact.columns)
    assert (tmp_path / "analytics__v_monthly_commodity_price.csv").exists()
    assert (tmp_path / "_manifest.txt").exists()

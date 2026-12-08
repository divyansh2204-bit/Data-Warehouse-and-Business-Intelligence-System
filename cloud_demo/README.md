# Free Streamlit portfolio demo

This standalone demo reads a fixed export from the original PostgreSQL warehouse. It does not require database credentials. It is a Streamlit presentation of the exported data, not the Power BI report itself.

## Deploy

In Streamlit Community Cloud choose:
- Repository: divyansh2204-bit/Data-Warehouse-and-Business-Intelligence-System
- Branch: free-streamlit-demo
- Main file: cloud_demo/app.py
- Python: 3.12

The requirements.txt beside app.py is the dependency file for this demo.

## Data and limits

Data supplied from the project export dated 28 November 2026. Coverage: January 2025 to October 2026. The monthly market/commodity export reconciles to 143,980 records, 73 markets and 148 commodities. Files in data/ are original CSV bytes compressed with gzip and base64 encoded for text-based transfer. app.py decodes them locally; there are no data downloads or database connections at runtime.

Price charts filter monthly market/commodity aggregates. They cannot filter individual dates, grades or varieties. Combined monthly averages are weighted by observation count to recover the mean across reports, not by trade volume. Across-market variation gives each market monthly mean equal weight and is not daily return volatility. Quality checks and overview always refer to the full snapshot. Unverified units require caution. No automatic refresh is configured.

The original PostgreSQL pipeline, Streamlit dashboard and Power BI report remain available in the repository.

## Validation

Streamlit AppTest covered initial render, state filtering and unit changes without exceptions. Snapshot totals and unique market/commodity/month keys were checked against the exported overview. Saved quality checks: 52 pass, 6 warn, 0 fail. These quality results were not rerun by this demo.

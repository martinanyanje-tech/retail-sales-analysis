"""Exercise each dashboard page after generating UCI exports."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
app = AppTest.from_file(str(ROOT / "dashboard_app.py"), default_timeout=60).run()
for page in ["Executive overview", "Commercial performance", "Transaction integrity", "Data quality"]:
    app.sidebar.radio[0].set_value(page).run()
    if app.exception:
        raise AssertionError(f"{page}: {app.exception}")
    if not any(header.value == page for header in app.header):
        raise AssertionError(f"Missing page: {page}")
print("All four dashboard pages rendered.")

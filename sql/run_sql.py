"""Run the commercial performance query against the classified data."""
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]


def main():
    connection = duckdb.connect(":memory:")
    try:
        connection.read_csv(str(ROOT / "data/classified_transactions.csv"), header=True).create_view("transactions")
        query = (ROOT / "sql/commercial_performance.sql").read_text(encoding="utf-8")
        result = connection.execute(query).df()
        out = ROOT / "reports/tables/sql_commercial_performance.csv"
        out.parent.mkdir(parents=True, exist_ok=True)
        result.to_csv(out, index=False)
        print(out)
    finally:
        connection.close()


if __name__ == "__main__":
    main()

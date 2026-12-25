# Retail Sales Analysis

Business intelligence and transaction integrity analysis of the UCI Online Retail dataset, covering 1 December 2010 to 9 December 2011.

Start with the [executive decision report](reports/executive_decision_report.md) for business questions, metric definitions, sensitivity results and proposed actions. The [calculation output](reports/tables/executive_sensitivity.json) can be regenerated with `python executive_analysis.py` after the pipeline prepares the data.

## Executive findings

The published analysis reports £10,642,110.80 in valid transaction revenue across 19,960 invoices. Provisional merchandise contributes £10,245,830.99. The UK accounts for 84.59% of valid transaction revenue. November 2011 was the strongest complete month. December is partial.

Revenue follows the IsValidSale flag and includes operational categories. It is not audited net revenue. The analysis found 2,742 eligible candidate reversal pairs and 128 pairs requiring review. Matching does not establish causation. Missing customer identifiers limit customer analysis.

## Reproduce the analysis

1. Install Python 3.12 and create a virtual environment.
2. Install dependencies with `python -m pip install -r requirements.txt`.
3. Obtain the UCI Online Retail dataset from the [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/352/online+retail). The source file is not included here.
4. Run `python fetch_uci.py` to download the source, then `python run_pipeline.py --input "data/Online Retail.xlsx"`. Alternatively supply your own copy of the UCI CSV or XLSX.
5. Run `python sql/run_sql.py` for the SQL breakdown.
6. Run `python -m unittest discover -s tests -v` for the dashboard calculation checks.

The pipeline writes cleaned and classified data under data, summaries under reports and Power BI exports under powerbi/exports. It runs the historical investigation scripts in dependency order. The manual evidence register contains selected UCI invoice pairs and is specific to this dataset. Review those relationships before applying the process to another source. Existing report files may be overwritten when the pipeline runs. Work on a copy if you need to preserve the published reports.

## Dashboard

The existing report is in [powerbi/project.pbix](powerbi/project.pbix). The [build guide](powerbi/BUILD_GUIDE.md) defines four pages and the [DAX measures](powerbi/measures.dax) define the new KPIs. Import the generated exports to build or update the report in Power BI Desktop.

## Project structure

- clean_data.py and classify_transactions.py prepare and classify records.
- exploratory_analysis.py produces business summaries and figures.
- validate_reversals.py and the investigation scripts produce candidate matches and evidence.
- build_analytical_report.py produces the detailed report.
- export_dashboard.py produces the Power BI fact tables.
- sql contains the commercial performance query and its DuckDB runner.
- tests contains calculation checks. GitHub Actions runs the checks on pushes and pull requests.

## Evidence and limitations

Read the [comprehensive report](reports/comprehensive_analytical_report.md) and [published KPI table](reports/tables/executive_kpis.csv). Product classification remains provisional. Customer IDs are missing in approximately 25.16% of cleaned rows. Candidate reversals and reissues require independent accounting evidence. The mean line unit price in the historical report differs from the quantity weighted price.

## Author

Martin Mwashi Anyanje · BSc Applied Statistics with IT, Maseno University
 
Dataset credit: Daqing Chen, Online Retail (2015), [DOI](https://doi.org/10.24432/C5BW33), CC BY 4.0.

## Interactive dashboard

After running the pipeline, install the optional dashboard dependencies with `python -m pip install -r requirements-dashboard.txt` and start `streamlit run dashboard_app.py`. The four views use the generated exports and historical report tables. The Power BI report remains available separately.

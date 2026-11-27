# Data

Ingestion downloads Online Retail II from UCI:

- URL: <https://archive.ics.uci.edu/dataset/502/online+retail+ii>
- Reproducible download: <https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip>
- Citation: Chen, D. (2012), Online Retail II, UCI Machine Learning Repository, DOI: 10.24432/C5CG6D (record published in 2019).
- Licence declared by UCI: CC BY 4.0.
- Extraction date: recorded in `audit.source_metadata` during ingestion; the first-run date is retained in the generated report.

The ZIP/Excel file is stored locally in `data/raw/`, excluded from Git and never sent to the model. `raw.online_retail_ii` preserves source rows with their source row number. `audit.source_metadata` stores the ZIP SHA-256 to detect content changes.

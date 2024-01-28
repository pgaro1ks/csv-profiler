# CSV Profiler

A lightweight tool that automatically generates comprehensive statistical profiles and quality reports for CSV datasets. Helps data analysts quickly understand the structure, quality, and statistical properties of CSV files.

## Installation

```bash
pip install -e .
```

Or install dependencies directly:

```bash
pip install -r requirements.txt
```

## Usage

### Command Line

```bash
# Generate HTML report
csv-profiler data.csv --output report.html

# Generate JSON profile
csv-profiler data.csv --format json --output profile.json

# Print summary to console
csv-profiler data.csv --format summary
```

### Python API

```python
from csv_profiler import CSVProfiler

# Create profiler and analyze
profiler = CSVProfiler("data.csv")
profile = profiler.generate_profile()

# Access statistics
print(profile.quality_score)
print(profile.columns["age"].statistics)

# Export reports
profiler.to_html("report.html")
profiler.to_json("profile.json")
```

## Features

- **Auto-detect column types**: Numeric, categorical, datetime, boolean, text
- **Type-specific statistics**: Mean/std for numeric, frequencies for categorical, date ranges for datetime
- **Data quality scoring**: Missing values, duplicates, outlier detection
- **Export formats**: HTML reports, JSON for programmatic use

## Output Example

```
Dataset Profile: data.csv
─────────────────────────
Rows: 10,000 | Columns: 15
Quality Score: 87/100

Column Summary:
  age (numeric): mean=34.5, std=12.3, missing=2.1%
  category (categorical): 5 unique values, top="A" (34%)
  created_at (datetime): 2020-01-01 to 2024-01-01
```

## License

MIT

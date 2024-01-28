"""Core profiling logic for CSV datasets."""

import json
from pathlib import Path
from typing import Optional, Union

import numpy as np
import pandas as pd
from scipy import stats

from .models import ColumnProfile, ColumnType, DatasetProfile, QualityIssues


class CSVProfiler:
    """Main profiler class for analyzing CSV datasets."""

    def __init__(self, filepath: Union[str, Path], **read_csv_kwargs):
        """Initialize profiler with a CSV file.

        Args:
            filepath: Path to the CSV file
            **read_csv_kwargs: Additional arguments passed to pandas.read_csv
        """
        self.filepath = Path(filepath)
        self.df = pd.read_csv(filepath, **read_csv_kwargs)
        self._profile: Optional[DatasetProfile] = None

    def generate_profile(self) -> DatasetProfile:
        """Generate a comprehensive profile of the dataset.

        Returns:
            DatasetProfile containing all analysis results
        """
        columns = {}
        for col in self.df.columns:
            columns[col] = self._profile_column(col)

        # Calculate overall quality score
        quality_score = self._calculate_quality_score(columns)

        # Detect duplicate rows
        duplicate_count = self.df.duplicated().sum()

        self._profile = DatasetProfile(
            filename=self.filepath.name,
            row_count=len(self.df),
            column_count=len(self.df.columns),
            columns=columns,
            quality_score=quality_score,
            duplicate_rows=int(duplicate_count),
        )
        return self._profile

    def _profile_column(self, column: str) -> ColumnProfile:
        """Generate profile for a single column."""
        series = self.df[column]
        col_type = self._detect_column_type(series)
        statistics = self._compute_statistics(series, col_type)
        quality_issues = self._detect_quality_issues(series, col_type)

        return ColumnProfile(
            name=column,
            dtype=str(series.dtype),
            column_type=col_type,
            statistics=statistics,
            quality_issues=quality_issues,
            missing_count=int(series.isna().sum()),
            missing_percentage=round(series.isna().sum() / len(series) * 100, 2),
            unique_count=int(series.nunique()),
        )

    def _detect_column_type(self, series: pd.Series) -> ColumnType:
        """Auto-detect the semantic type of a column."""
        # Try datetime first
        if series.dtype == "object":
            try:
                pd.to_datetime(series.dropna().head(100))
                return ColumnType.DATETIME
            except (ValueError, TypeError):
                pass

        # Check for boolean
        unique_vals = series.dropna().unique()
        if len(unique_vals) <= 2:
            bool_vals = {True, False, 0, 1, "true", "false", "yes", "no", "0", "1"}
            if all(str(v).lower() in {str(b).lower() for b in bool_vals} for v in unique_vals):
                return ColumnType.BOOLEAN

        # Check for numeric
        if pd.api.types.is_numeric_dtype(series):
            return ColumnType.NUMERIC

        # Check for categorical (low cardinality)
        if series.nunique() / len(series) < 0.05 or series.nunique() < 20:
            return ColumnType.CATEGORICAL

        return ColumnType.TEXT

    def _compute_statistics(self, series: pd.Series, col_type: ColumnType) -> dict:
        """Compute type-specific statistics."""
        stats_dict = {}

        if col_type == ColumnType.NUMERIC:
            clean_series = series.dropna()
            stats_dict = {
                "mean": round(float(clean_series.mean()), 4),
                "std": round(float(clean_series.std()), 4),
                "min": float(clean_series.min()),
                "max": float(clean_series.max()),
                "median": float(clean_series.median()),
                "q25": float(clean_series.quantile(0.25)),
                "q75": float(clean_series.quantile(0.75)),
                "skewness": round(float(clean_series.skew()), 4),
                "kurtosis": round(float(clean_series.kurtosis()), 4),
            }

        elif col_type == ColumnType.CATEGORICAL:
            value_counts = series.value_counts()
            top_values = value_counts.head(10).to_dict()
            stats_dict = {
                "unique_values": int(series.nunique()),
                "top_values": {str(k): int(v) for k, v in top_values.items()},
                "mode": str(value_counts.index[0]) if len(value_counts) > 0 else None,
                "mode_frequency": int(value_counts.iloc[0]) if len(value_counts) > 0 else 0,
            }

        elif col_type == ColumnType.DATETIME:
            try:
                dt_series = pd.to_datetime(series.dropna())
                stats_dict = {
                    "min_date": str(dt_series.min()),
                    "max_date": str(dt_series.max()),
                    "date_range_days": int((dt_series.max() - dt_series.min()).days),
                }
            except (ValueError, TypeError):
                stats_dict = {"error": "Could not parse dates"}

        elif col_type == ColumnType.BOOLEAN:
            value_counts = series.value_counts()
            stats_dict = {
                "true_count": int(value_counts.get(True, value_counts.get(1, value_counts.get("true", 0)))),
                "false_count": int(value_counts.get(False, value_counts.get(0, value_counts.get("false", 0)))),
            }

        elif col_type == ColumnType.TEXT:
            clean_series = series.dropna().astype(str)
            stats_dict = {
                "avg_length": round(clean_series.str.len().mean(), 2),
                "min_length": int(clean_series.str.len().min()),
                "max_length": int(clean_series.str.len().max()),
            }

        return stats_dict

    def _detect_quality_issues(self, series: pd.Series, col_type: ColumnType) -> QualityIssues:
        """Detect potential data quality issues in a column."""
        outlier_count = 0
        outlier_indices = []

        if col_type == ColumnType.NUMERIC:
            clean_series = series.dropna()
            if len(clean_series) > 0:
                z_scores = np.abs(stats.zscore(clean_series))
                outlier_mask = z_scores > 3
                outlier_count = int(outlier_mask.sum())
                outlier_indices = clean_series[outlier_mask].index.tolist()[:10]

        return QualityIssues(
            has_missing=series.isna().any(),
            has_outliers=outlier_count > 0,
            outlier_count=outlier_count,
            outlier_indices=outlier_indices,
        )

    def _calculate_quality_score(self, columns: dict[str, ColumnProfile]) -> int:
        """Calculate overall data quality score (0-100)."""
        score = 100.0

        # Penalize for missing values
        avg_missing = np.mean([c.missing_percentage for c in columns.values()])
        score -= avg_missing * 0.5

        # Penalize for outliers
        total_outliers = sum(c.quality_issues.outlier_count for c in columns.values())
        outlier_penalty = min(total_outliers * 0.1, 20)
        score -= outlier_penalty

        # Penalize for duplicates
        dup_pct = self.df.duplicated().sum() / len(self.df) * 100
        score -= dup_pct * 0.3

        return max(0, min(100, int(score)))

    def to_json(self, filepath: Optional[Union[str, Path]] = None) -> str:
        """Export profile as JSON.

        Args:
            filepath: Optional path to save JSON file

        Returns:
            JSON string of the profile
        """
        if self._profile is None:
            self.generate_profile()

        json_str = self._profile.to_json()

        if filepath:
            Path(filepath).write_text(json_str)

        return json_str

    def to_html(self, filepath: Union[str, Path]) -> None:
        """Export profile as HTML report.

        Args:
            filepath: Path to save HTML file
        """
        if self._profile is None:
            self.generate_profile()

        from jinja2 import Template

        template = Template(HTML_TEMPLATE)
        html = template.render(profile=self._profile)
        Path(filepath).write_text(html)

    def summary(self) -> str:
        """Generate a text summary of the profile."""
        if self._profile is None:
            self.generate_profile()

        p = self._profile
        lines = [
            f"Dataset Profile: {p.filename}",
            "─" * 40,
            f"Rows: {p.row_count:,} | Columns: {p.column_count}",
            f"Quality Score: {p.quality_score}/100",
            f"Duplicate Rows: {p.duplicate_rows:,}",
            "",
            "Column Summary:",
        ]

        for name, col in p.columns.items():
            type_str = col.column_type.value
            stats_summary = self._format_stats_summary(col)
            lines.append(f"  {name} ({type_str}): {stats_summary}, missing={col.missing_percentage}%")

        return "\n".join(lines)

    def _format_stats_summary(self, col: ColumnProfile) -> str:
        """Format statistics summary for display."""
        s = col.statistics
        if col.column_type == ColumnType.NUMERIC:
            return f"mean={s.get('mean', 'N/A')}, std={s.get('std', 'N/A')}"
        elif col.column_type == ColumnType.CATEGORICAL:
            return f"{s.get('unique_values', 0)} unique, top=\"{s.get('mode', 'N/A')}\""
        elif col.column_type == ColumnType.DATETIME:
            return f"{s.get('min_date', 'N/A')} to {s.get('max_date', 'N/A')}"
        return f"{col.unique_count} unique values"


# HTML template for reports
HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
    <title>CSV Profile: {{ profile.filename }}</title>
    <style>
        body { font-family: -apple-system, sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; }
        h1 { color: #333; }
        .summary { background: #f5f5f5; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
        .score { font-size: 2em; font-weight: bold; color: {% if profile.quality_score >= 80 %}#22c55e{% elif profile.quality_score >= 60 %}#eab308{% else %}#ef4444{% endif %}; }
        .column { border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 8px; }
        .column h3 { margin-top: 0; }
        .stats { display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px; }
        .stat { background: #f9f9f9; padding: 10px; border-radius: 4px; }
        .stat-label { font-size: 0.8em; color: #666; }
        .stat-value { font-weight: bold; }
        .warning { color: #eab308; }
        .error { color: #ef4444; }
    </style>
</head>
<body>
    <h1>CSV Profile: {{ profile.filename }}</h1>
    <div class="summary">
        <div class="score">Quality Score: {{ profile.quality_score }}/100</div>
        <p>Rows: {{ "{:,}".format(profile.row_count) }} | Columns: {{ profile.column_count }} | Duplicates: {{ profile.duplicate_rows }}</p>
    </div>
    <h2>Columns</h2>
    {% for name, col in profile.columns.items() %}
    <div class="column">
        <h3>{{ name }} <small>({{ col.column_type.value }})</small></h3>
        <p>Missing: {{ col.missing_percentage }}% ({{ col.missing_count }} values) | Unique: {{ col.unique_count }}</p>
        <div class="stats">
            {% for key, value in col.statistics.items() %}
            {% if key != 'top_values' %}
            <div class="stat"><div class="stat-label">{{ key }}</div><div class="stat-value">{{ value }}</div></div>
            {% endif %}
            {% endfor %}
        </div>
        {% if col.quality_issues.has_outliers %}
        <p class="warning">⚠ {{ col.quality_issues.outlier_count }} potential outliers detected</p>
        {% endif %}
    </div>
    {% endfor %}
</body>
</html>
"""

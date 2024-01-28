"""Data models for CSV profiling results."""

import json
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Any, Optional


class ColumnType(Enum):
    """Semantic types for columns."""

    NUMERIC = "numeric"
    CATEGORICAL = "categorical"
    DATETIME = "datetime"
    BOOLEAN = "boolean"
    TEXT = "text"


@dataclass
class QualityIssues:
    """Data quality issues detected in a column."""

    has_missing: bool = False
    has_outliers: bool = False
    outlier_count: int = 0
    outlier_indices: list = field(default_factory=list)


@dataclass
class ColumnProfile:
    """Profile of a single column."""

    name: str
    dtype: str
    column_type: ColumnType
    statistics: dict[str, Any]
    quality_issues: QualityIssues
    missing_count: int
    missing_percentage: float
    unique_count: int


@dataclass
class DatasetProfile:
    """Complete profile of a CSV dataset."""

    filename: str
    row_count: int
    column_count: int
    columns: dict[str, ColumnProfile]
    quality_score: int
    duplicate_rows: int

    def to_json(self) -> str:
        """Convert profile to JSON string."""
        return json.dumps(self._to_dict(), indent=2, default=str)

    def _to_dict(self) -> dict:
        """Convert to dictionary with proper serialization."""
        result = {
            "filename": self.filename,
            "row_count": self.row_count,
            "column_count": self.column_count,
            "quality_score": self.quality_score,
            "duplicate_rows": self.duplicate_rows,
            "columns": {},
        }

        for name, col in self.columns.items():
            result["columns"][name] = {
                "name": col.name,
                "dtype": col.dtype,
                "column_type": col.column_type.value,
                "statistics": col.statistics,
                "quality_issues": asdict(col.quality_issues),
                "missing_count": col.missing_count,
                "missing_percentage": col.missing_percentage,
                "unique_count": col.unique_count,
            }

        return result

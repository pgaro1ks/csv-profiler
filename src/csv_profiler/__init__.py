"""CSV Profiler - Lightweight statistical profiling for CSV datasets."""

from .profiler import CSVProfiler
from .models import DatasetProfile, ColumnProfile, ColumnType

__version__ = "0.1.0"
__all__ = ["CSVProfiler", "DatasetProfile", "ColumnProfile", "ColumnType"]

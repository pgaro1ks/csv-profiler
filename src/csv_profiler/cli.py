"""Command-line interface for CSV Profiler."""

import argparse
import sys
from pathlib import Path

from .profiler import CSVProfiler


def main():
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        prog="csv-profiler",
        description="Generate statistical profiles and quality reports for CSV datasets",
    )
    parser.add_argument(
        "input",
        type=str,
        help="Path to the input CSV file",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Path to the output file",
    )
    parser.add_argument(
        "--format", "-f",
        type=str,
        choices=["html", "json", "summary"],
        default="summary",
        help="Output format (default: summary)",
    )

    args = parser.parse_args()

    # Validate input file
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: File not found: {args.input}", file=sys.stderr)
        sys.exit(1)

    if not input_path.suffix.lower() == ".csv":
        print(f"Warning: File does not have .csv extension: {args.input}", file=sys.stderr)

    # Create profiler and generate profile
    try:
        profiler = CSVProfiler(input_path)
        profiler.generate_profile()
    except Exception as e:
        print(f"Error reading CSV file: {e}", file=sys.stderr)
        sys.exit(1)

    # Output based on format
    if args.format == "summary":
        print(profiler.summary())
    elif args.format == "json":
        json_output = profiler.to_json()
        if args.output:
            Path(args.output).write_text(json_output)
            print(f"JSON profile saved to: {args.output}")
        else:
            print(json_output)
    elif args.format == "html":
        if not args.output:
            args.output = input_path.stem + "_profile.html"
        profiler.to_html(args.output)
        print(f"HTML report saved to: {args.output}")


if __name__ == "__main__":
    main()

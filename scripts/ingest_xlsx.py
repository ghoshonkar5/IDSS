"""
CLI wrapper for xlsx ingestor.
Run: python scripts/ingest_xlsx.py --file path/to/file.xlsx --write-db
"""
import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.ingestion.xlsx_ingestor import ingest

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--file",     required=True)
    parser.add_argument("--write-db", action="store_true")
    parser.add_argument("--version",  default="v1")
    args = parser.parse_args()
    ingest(args.file, write_db=args.write_db, version=args.version)
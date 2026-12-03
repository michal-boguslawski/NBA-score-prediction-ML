from pathlib import Path

DATA_PATH = Path(__file__).parent.parent.parent.parent / "data"
RAW_PATH = DATA_PATH / "raw"
INTERIM_PATH = DATA_PATH / "interim"
PROCESSED_PATH = DATA_PATH / "processed"
QUARANTINE_PATH = DATA_PATH / "quarantine"

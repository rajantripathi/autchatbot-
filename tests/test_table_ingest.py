import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.getcwd())

from rag.ingest import DocumentIngester


@pytest.fixture
def timetable_csv(tmp_path):
    content = """Day,Start,End,Course,Instructor
Monday,09:00,10:00,Algebra,Prof. Newton
Wednesday,11:30,12:45,Physics,Dr. Curie
Friday,14:15,15:30,History,Dr. King
"""
    csv_path = tmp_path / "timetable.csv"
    csv_path.write_text(content.strip() + "\n", encoding="utf-8")
    return csv_path


class DummyStore:
    def __init__(self):
        self.calls = []

    def add_documents(self, texts, metadatas, ids):
        self.calls.append({
            "texts": texts,
            "metadatas": metadatas,
            "ids": ids,
        })


def _build_ingester(tmp_path):
    ingester = DocumentIngester.__new__(DocumentIngester)
    ingester.index_path = str(tmp_path / "index.json")
    ingester.store = DummyStore()
    ingester.index = {"documents": {}}
    return ingester


def test_table_ingest_creates_row_chunks(tmp_path, timetable_csv):
    ingester = _build_ingester(tmp_path)

    result = DocumentIngester.ingest_file(ingester, str(timetable_csv))

    assert result["status"] == "success"
    assert result["chunks"] == 3

    assert len(ingester.store.calls) == 1
    store_call = ingester.store.calls[0]

    texts = store_call["texts"]
    metadatas = store_call["metadatas"]

    assert len(texts) == 3
    assert all("row" in text.lower() for text in texts)
    assert "algebra" in texts[0].lower()
    assert "physics" in texts[1].lower()
    assert "history" in texts[2].lower()

    for idx, metadata in enumerate(metadatas, start=1):
        assert metadata["row_number"] == idx
        assert metadata["rows"] == 3
        assert metadata["columns"] == 5
        assert metadata["table_columns"] == ["Day", "Start", "End", "Course", "Instructor"]
        assert metadata["row_values"]["Day"].lower() in texts[idx - 1].lower()

    index_path = Path(ingester.index_path)
    assert index_path.exists()

    with index_path.open("r", encoding="utf-8") as fh:
        index_data = json.load(fh)

    stored_document = next(iter(index_data["documents"].values()))
    assert stored_document["n_chunks"] == 3

"""Loads docs/ into the database: python -m app.ingest"""
from . import ai, store

if __name__ == "__main__":
    print(store.ingest("docs", ai.load()), "passages loaded")

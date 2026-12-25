"""Realtime Job Market Pipeline.

Ingests job postings from multiple sources, normalizes and deduplicates
them, enriches them with skills/seniority/remote-type, and serves search
plus labour-market analytics over a FastAPI REST API.

Made by ELN
"""

__version__ = "1.0.0"

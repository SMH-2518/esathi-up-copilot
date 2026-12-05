"""Compatibility re-export for VernacularClient (pure Gemini + Groq failover + Edge-TTS)."""

from src.vernacular_client import VernacularClient

BhashiniClient = VernacularClient

__all__ = ["VernacularClient", "BhashiniClient"]

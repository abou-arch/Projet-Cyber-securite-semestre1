"""Figures sans fenêtre pendant les tests : Tk échoue parfois avec le Python du Microsoft Store."""
import os

os.environ.setdefault("MPLBACKEND", "Agg")

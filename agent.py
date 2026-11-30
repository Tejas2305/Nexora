"""Entry point for the scorer: python evaluate.py --agent agent.py

The agent lives in the nexora package; this file only exposes it where evaluate.py looks.
"""
from nexora.agent import MAX_FINISH_SEARCHES, RELAXATION_ORDER, Agent

__all__ = ["Agent", "MAX_FINISH_SEARCHES", "RELAXATION_ORDER"]

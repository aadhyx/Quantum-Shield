"""Local read-only HTTP interface for the Q-SHIELD research evidence package."""

from qshield.api.server import EvidenceService, create_server, serve

__all__ = ["EvidenceService", "create_server", "serve"]

"""
Background tasks module.
"""

from app.tasks.auto_publish import run_auto_publish_workflow

__all__ = ["run_auto_publish_workflow"]

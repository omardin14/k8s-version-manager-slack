"""
Slack App Module

Slack integration for version manager notifications.
"""

from .client import SlackClient
from .formatter import SlackFormatter
from .notifier import SlackNotifier

__all__ = ['SlackClient', 'SlackFormatter', 'SlackNotifier']


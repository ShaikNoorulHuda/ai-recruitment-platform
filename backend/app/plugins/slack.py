"""Slack integration (reference plugin).

Disabled by default. When enabled and a webhook URL is configured via the
SLACK_WEBHOOK_URL environment variable, it posts recruiting events to Slack.
Without a webhook it logs the message — useful as a template for new plugins.
"""

import json
import logging
import os
import urllib.request

from app.platform.plugins import TalentOSPlugin

logger = logging.getLogger("talentos.plugins.slack")

_MESSAGES = {
    "candidate.created": "New candidate: *{name}*",
    "application.stage_changed": "*{name}* moved to *{stage}*",
    "interview.scheduled": "Interview scheduled: *{title}*",
    "email.sent": "Email sent to *{to}*: {subject}",
    "offer.approved": "Offer approved for *{name}* 🎉",
}


class SlackPlugin(TalentOSPlugin):
    key = "slack"
    name = "Slack"
    vendor = "Slack Technologies"
    category = "messaging"
    version = "1.0.0"
    enabled_by_default = False

    def on_event(self, event: str, payload: dict) -> None:
        template = _MESSAGES.get(event)
        if not template:
            return
        try:
            text = template.format(**payload)
        except KeyError:
            text = f"{event}: {payload}"
        webhook = os.environ.get("SLACK_WEBHOOK_URL", "")
        if not webhook:
            logger.info("slack (dry-run): %s", text)
            return
        req = urllib.request.Request(
            webhook,
            data=json.dumps({"text": text}).encode(),
            headers={"Content-Type": "application/json"},
        )
        urllib.request.urlopen(req, timeout=5)

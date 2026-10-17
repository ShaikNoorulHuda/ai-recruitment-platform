# Plugin Guide

Integrations are drop-in modules under `backend/app/plugins/`. Dropping a file
there is the whole installation — no core code changes, ever.

## Writing a plugin

```python
# backend/app/plugins/teams.py
from app.platform.plugins import TalentOSPlugin

class TeamsPlugin(TalentOSPlugin):
    key = "teams"                 # unique slug
    name = "Microsoft Teams"
    vendor = "Microsoft"
    category = "messaging"        # messaging | calendar | job_board | ats | video | other
    version = "1.0.0"
    enabled_by_default = False

    def on_enable(self):          # optional lifecycle hooks
        ...

    def on_event(self, event: str, payload: dict) -> None:
        if event == "interview.scheduled":
            self._post_card(payload)
```

Restart the backend — the registry (`app/platform/plugins.py`) auto-discovers
every `TalentOSPlugin` subclass in the package at startup.

## Events

Core publishes through `platform.plugins.emit(event, payload)`:

| Event | Payload keys |
|---|---|
| `candidate.created` | name, id |
| `application.stage_changed` | name, stage, application_id |
| `interview.scheduled` | title, id, candidate |
| `email.sent` | to, subject |
| `offer.approved` | name, application_id |

`emit()` accepts any event name — new events need no registry change.
Handler failures are logged and swallowed; a broken plugin can never break a
user request.

## Managing plugins

- `GET  /api/platform/plugins` — list (any authenticated user)
- `POST /api/platform/plugins/{key}  {"enabled": true}` — toggle (admin;
  audited)

Plugins requiring the Enterprise tier are gated by the `api_integrations`
feature (see FEATURE_FLAGS.md).

## Reference implementation

`app/plugins/slack.py` — posts recruiting events to a Slack webhook
(`SLACK_WEBHOOK_URL` env var); logs in dry-run mode without one. Copy it as a
template for Teams, LinkedIn, Indeed, Workday, Greenhouse, Ashby, Zoom,
Google Calendar, Outlook, etc.

## Roadmap

Planned extensions (see ROADMAP.md): plugin-owned settings schema (rendered in
the admin UI), inbound webhooks (`/api/hooks/{plugin}`), and OAuth handshake
helpers for vendor APIs.

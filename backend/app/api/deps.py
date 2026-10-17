import json


def loads(s, default=None):
    try:
        return json.loads(s) if s else (default if default is not None else [])
    except Exception:
        return default if default is not None else []


def dumps(v) -> str:
    return json.dumps(v if v is not None else [])

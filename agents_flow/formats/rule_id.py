"""The form of a permission rule id (`rules.toml` `[[rule]] id`, project config `[permissions] off`)."""

import re

RULE_ID = re.compile(r"[a-z0-9-]+")

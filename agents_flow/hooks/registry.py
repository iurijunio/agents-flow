"""The handler maps the runner dispatches over, joined in a fixed order.

Each hook package exports `HANDLERS` from its own module; add it to `merge_maps` here. Order:
tracking (state only), guards, checks (includes the retry limit), edits, output, context.
"""

from agents_flow.hooks.checks import HANDLERS as CHECK_HANDLERS
from agents_flow.hooks.context import HANDLERS as CONTEXT_HANDLERS
from agents_flow.hooks.edits import HANDLERS as EDIT_HANDLERS
from agents_flow.hooks.guards import HANDLERS as GUARD_HANDLERS
from agents_flow.hooks.handlers import merge_maps
from agents_flow.hooks.output import HANDLERS as OUTPUT_HANDLERS
from agents_flow.hooks.tracking import HANDLERS as TRACKING_HANDLERS

HANDLERS = merge_maps(
    TRACKING_HANDLERS,
    GUARD_HANDLERS,
    CHECK_HANDLERS,
    EDIT_HANDLERS,
    OUTPUT_HANDLERS,
    CONTEXT_HANDLERS,
)

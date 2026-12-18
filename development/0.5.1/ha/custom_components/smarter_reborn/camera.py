"""FridgeCam entity placeholder (read-only, no image fetch without verified auth)."""
from __future__ import annotations

# Intentionally not registering a camera entity yet.
# Reason: no verified legitimate API endpoint/auth/image retrieval path for SFC01 in this project.
# Avoids exposing broken/unsafe camera behavior.

async def async_setup_entry(*args, **kwargs):
    return None

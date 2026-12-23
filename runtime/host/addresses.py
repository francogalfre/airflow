from __future__ import annotations

from vendor.opendive.mac.ax import plain as _plain
from vendor.opendive.mac.tree import MAX_TEXT

ADDRESS_TYPES = frozenset({"NSURL", "__NSCFURL"})


def plain(value: object, max_text: int = MAX_TEXT) -> object:
    """The vendored conversion of a value, with an address told by its type before anything else is asked of it.

    Asking an address whether it is an array costs over a hundred times more than reading it, and a page
    has one for each link.
    """
    if type(value).__name__ not in ADDRESS_TYPES:
        return _plain(value, max_text)

    try:
        return str(value.absoluteString() or "")
    except Exception:  # noqa: BLE001  an address that cannot be read is no value, as in the vendored conversion
        return None

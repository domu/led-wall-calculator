import re
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo


def pdf_filename(prefix, customer=""):
    """Build a filesystem-safe name with a unique, final local timestamp."""
    name = re.sub(r"[^\w-]+", "_", str(customer).strip(), flags=re.UNICODE).strip("_-")[:100]
    timestamp = datetime.now(ZoneInfo("Europe/Rome")).strftime("%Y%m%d_%H%M%S_%f")
    parts = [prefix, name, uuid4().hex[:12], timestamp]
    return "_".join(part for part in parts if part) + ".pdf"

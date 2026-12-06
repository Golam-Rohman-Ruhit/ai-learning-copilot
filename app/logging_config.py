"""Central logging setup."""
import logging
import sys


def setup_logging(level: int = logging.INFO) -> None:
    """Configure the root logger to stream to stdout; idempotent."""
    root = logging.getLogger()
    root.setLevel(level)
    if any(getattr(h, "stream", None) is not None for h in root.handlers):
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    root.addHandler(handler)

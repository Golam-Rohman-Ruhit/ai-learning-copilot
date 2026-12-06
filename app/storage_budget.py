"""Hard storage budget (9.5 GB) with breaker and reminder.

The owner cannot pay for overage, so nothing in the system may push total
storage past the budget: uploads, seeds and corpus fetches all check here.
"""
from app.config import Settings

REMINDER_RATIO = 0.90


def budget_bytes(settings: Settings | None = None) -> float:
    settings = settings or Settings()
    return settings.storage_budget_gb * 1024 ** 3


def reminder_bytes(settings: Settings | None = None) -> float:
    return REMINDER_RATIO * budget_bytes(settings)


def usage_percent(used_bytes: float, settings: Settings | None = None) -> float:
    return 100.0 * used_bytes / budget_bytes(settings)


def storage_message(used_bytes: float, settings: Settings | None = None) -> str:
    percent = usage_percent(used_bytes, settings)
    message = (
        f"Storage: {used_bytes / 1024 ** 3:.2f} GB of "
        f"{budget_bytes(settings) / 1024 ** 3:.1f} GB budget ({percent:.1f}%)"
    )
    if percent >= 100 * REMINDER_RATIO:
        message += (
            " — ⚠️ REMINDER: nearing the hard 9.5 GB limit. Do not add more "
            "materials until space is freed or the budget is raised."
        )
    return message


def check_budget(
    current: float, incoming: float = 0.0, settings: Settings | None = None
) -> tuple[bool, str]:
    """Breaker: refuse the operation if it would exceed the budget."""
    total = current + incoming
    limit = budget_bytes(settings)
    if total > limit:
        return False, (
            f"Storage budget exceeded: {total / 1024 ** 3:.2f} GB would go over "
            f"the hard limit of {limit / 1024 ** 3:.1f} GB. Operation blocked."
        )
    return True, storage_message(total, settings)

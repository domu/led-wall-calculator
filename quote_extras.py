from decimal import Decimal

PLAYER_PRICES = {"none": Decimal("0"), "Windows": Decimal("700"), "Android": Decimal("250")}


def quote_extras(player="none", novisign=False, remote=False):
    """Return one-off, annual license and annual support extras; remote is Windows-only."""
    if player not in PLAYER_PRICES:
        raise ValueError("Unknown player")
    return {
        "player": player,
        "one_off": PLAYER_PRICES[player],
        "annual": Decimal("250") if novisign else Decimal("0"),
        "remote_annual": Decimal("60") if remote and player == "Windows" else Decimal("0"),
    }

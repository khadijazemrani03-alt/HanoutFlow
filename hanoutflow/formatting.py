"""Formatage des montants, dates et nombres à la française (DH)."""

from __future__ import annotations

from datetime import date, datetime, timedelta

MOIS_FR = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]
JOURS_FR = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def format_mad(value: float | None, decimals: int = 2, suffix: bool = True) -> str:
    """Formate un montant : 1234.5 -> « 1 234,50 DH »."""
    value = float(value or 0)
    text = f"{value:,.{decimals}f}".replace(",", " ").replace(".", ",")
    if text in ("-0,00", "-0"):
        text = text[1:]
    return f"{text} DH" if suffix else text


def format_mad_short(value: float | None) -> str:
    """Format compact pour les grands nombres : 1,25 M DH."""
    value = float(value or 0)
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:.2f}".replace(".", ",") + " M DH"
    if abs(value) >= 100_000:
        return f"{value / 1000:.0f} k DH"
    return format_mad(value, decimals=0 if value == int(value) else 2)


def format_number(value: float | None, decimals: int = 0) -> str:
    value = float(value or 0)
    text = f"{value:,.{decimals}f}".replace(",", " ").replace(".", ",")
    return text


def format_qty(value: float | None) -> str:
    value = float(value or 0)
    if value == int(value):
        return format_number(value, 0)
    return format_number(value, 2)


def format_pct(value: float | None, decimals: int = 1, signed: bool = False) -> str:
    value = float(value or 0)
    sign = "+" if signed and value > 0 else ""
    return f"{sign}{value:.{decimals}f}".replace(".", ",") + " %"


def format_date_fr(value: date | datetime | str | None, with_year: bool = True) -> str:
    """Formate une date : 01/12/2026 ou 1 décembre 2026."""
    parsed = to_date(value)
    if parsed is None:
        return "—"
    if with_year:
        return parsed.strftime("%d/%m/%Y")
    return f"{parsed.day} {MOIS_FR[parsed.month - 1]}"


def format_date_long(value: date | datetime | str | None) -> str:
    parsed = to_date(value)
    if parsed is None:
        return "—"
    return f"{JOURS_FR[parsed.weekday()].capitalize()} {parsed.day} {MOIS_FR[parsed.month - 1]} {parsed.year}"


def format_datetime_fr(value: str | datetime | None) -> str:
    if value is None:
        return "—"
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value[:19])
        except ValueError:
            return value
    return value.strftime("%d/%m/%Y à %H:%M")


def to_date(value: date | datetime | str | None) -> date | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return datetime.fromisoformat(str(value)[:10]).date()
    except ValueError:
        return None


def day_start(d: date | None = None) -> str:
    d = d or date.today()
    return f"{d.isoformat()} 00:00:00"


def day_end(d: date | None = None) -> str:
    """Borne exclusive du lendemain."""
    d = d or date.today()
    return f"{(d + timedelta(days=1)).isoformat()} 00:00:00"


def period_bounds(days: int, end: date | None = None) -> tuple[str, str]:
    """Retourne (début inclus, fin inclusive) sur `days` jours, aujourd'hui compris."""
    end = end or date.today()
    start = end - timedelta(days=max(days, 1) - 1)
    return f"{start.isoformat()} 00:00:00", f"{end.isoformat()} 23:59:59"


def month_bounds(ref: date | None = None) -> tuple[date, date]:
    ref = ref or date.today()
    start = ref.replace(day=1)
    if ref.month == 12:
        nxt = date(ref.year + 1, 1, 1)
    else:
        nxt = date(ref.year, ref.month + 1, 1)
    return start, nxt - timedelta(days=1)


def previous_period(days: int, end: date | None = None) -> tuple[str, str]:
    """Période précédente de même durée, pour les comparaisons."""
    end = end or date.today()
    prev_end = end - timedelta(days=days)
    prev_start = prev_end - timedelta(days=days - 1)
    return f"{prev_start.isoformat()} 00:00:00", f"{prev_end.isoformat()} 23:59:59"


def delta_pct(current: float, previous: float) -> float | None:
    if previous <= 0:
        return None
    return (current - previous) / previous * 100


def fr_day_short(d: date) -> str:
    return ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"][d.weekday()]


def time_ago(value: str | datetime | None) -> str:
    if value is None:
        return "—"
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value[:19])
        except ValueError:
            return "—"
    now = datetime.now()
    diff = now - value
    minutes = int(diff.total_seconds() // 60)
    if minutes < 1:
        return "à l'instant"
    if minutes < 60:
        return f"il y a {minutes} min"
    hours = minutes // 60
    if hours < 24:
        return f"il y a {hours} h"
    days = hours // 24
    if days == 1:
        return "hier"
    if days < 7:
        return f"il y a {days} jours"
    return format_date_fr(value)

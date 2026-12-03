"""Géométrie du bandeau : bords, redimensionnement, aimantation, presets.

Fonctions pures, sans GTK : tout se teste sans écran.
"""
from __future__ import annotations

BORDS = ("n", "s", "e", "w", "ne", "nw", "se", "sw")

TAILLE_MIN = (480, 140)
TOLERANCE_BORD = 10
TOLERANCE_AIMANT = 10

PRESETS = {
    "S": (620, 170, 80),
    "M": (900, 250, 160),
    "L": (1120, 330, 160),
}


def borner(rect, zone) -> list[int]:
    zx, zy, zw, zh = (int(v) for v in zone)
    x, y, w, h = (int(v) for v in rect)
    w = max(TAILLE_MIN[0], min(zw, w))
    h = max(TAILLE_MIN[1], min(zh, h))
    x = max(zx, min(zx + zw - w, x))
    y = max(zy, min(zy + zh - h, y))
    return [x, y, w, h]


def bord_sous_pointeur(rect, px: float, py: float, tolerance: int = TOLERANCE_BORD):
    """Renvoie 'n', 'se', 'w'… ou None si le pointeur n'est pas sur un bord."""
    x, y, w, h = rect
    if not (x <= px <= x + w and y <= py <= y + h):
        return None
    bord = ""
    if py < y + tolerance:
        bord += "n"
    elif py > y + h - tolerance:
        bord += "s"
    if px < x + tolerance:
        bord += "w"
    elif px > x + w - tolerance:
        bord += "e"
    return bord or None


def redimensionner(rect, bord: str, dx: float, dy: float, zone,
                   minw: int = TAILLE_MIN[0], minh: int = TAILLE_MIN[1]) -> list[int]:
    """Applique un déplacement de bord. Les bords non concernés ne bougent pas."""
    x, y, w, h = (int(v) for v in rect)
    zx, zy, zw, zh = (int(v) for v in zone)
    g, t, d, b = x, y, x + w, y + h

    if "w" in bord:
        g = min(d - minw, max(zx, g + dx))
    if "e" in bord:
        d = max(g + minw, min(zx + zw, d + dx))
    if "n" in bord:
        t = min(b - minh, max(zy, t + dy))
    if "s" in bord:
        b = max(t + minh, min(zy + zh, b + dy))
    return [int(g), int(t), int(d - g), int(b - t)]


def deplacer(rect, dx: float, dy: float, zone) -> list[int]:
    zx, zy, zw, zh = (int(v) for v in zone)
    x, y, w, h = (int(v) for v in rect)
    x = max(zx, min(zx + zw - w, int(x + dx)))
    y = max(zy, min(zy + zh - h, int(y + dy)))
    return [x, y, w, h]


def aimanter(rect, zone, tolerance: int = TOLERANCE_AIMANT) -> list[int]:
    """Colle le bandeau aux bords de la zone utile (panneau, bords d'écran)."""
    zx, zy, zw, zh = (int(v) for v in zone)
    x, y, w, h = (int(v) for v in rect)

    if abs(x - zx) <= tolerance:
        x = zx
    if abs((x + w) - (zx + zw)) <= tolerance:
        x = zx + zw - w
    if abs(y - zy) <= tolerance:
        y = zy
    if abs((y + h) - (zy + zh)) <= tolerance:
        y = zy + zh - h
    return [x, y, w, h]


def preset(nom: str, zone, camera_x: float = 0.5) -> list[int]:
    """Taille S/M/L, centrée sur l'axe de la caméra, collée en bas de la zone."""
    zx, zy, zw, zh = (int(v) for v in zone)
    pw, ph, _ancre = PRESETS.get(nom, PRESETS["M"])
    w = max(TAILLE_MIN[0], min(zw, pw))
    h = max(TAILLE_MIN[1], min(zh, ph))
    cx = zx + int(zw * max(0.0, min(1.0, camera_x)))
    x = max(zx, min(zx + zw - w, cx - w // 2))
    y = zy + zh - h
    return [x, y, w, h]


def ancre_effective(ancre: int, hauteur: int) -> int:
    """Distance réelle du bord bas à la ligne de lecture.

    On garde toujours au moins 90 px de texte à venir sous l'ancre, sinon on
    ne lit plus rien à l'avance.
    """
    return max(60, min(int(ancre), max(60, hauteur - 90)))


def camera_x(zone, fraction: float) -> int:
    zx, _zy, zw, _zh = (int(v) for v in zone)
    return zx + int(zw * max(0.0, min(1.0, fraction)))


# --------------------------------------------------------------- défilement
def borner_offset(offset: float, maximum: float) -> float:
    """Garde le défilement dans [0, maximum], bornes incluses."""
    return max(0.0, min(max(0.0, float(maximum)), float(offset)))


def ligne_courante(blocs: list[dict], offset: float) -> int:
    """Index du bloc posé sur la ligne de lecture à `offset`."""
    for i, bloc in enumerate(blocs):
        if bloc["y"] + bloc["h"] >= offset:
            return i
    return max(0, len(blocs) - 1)

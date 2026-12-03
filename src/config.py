"""Réglages persistants, valeurs par défaut et validation.

Aucune dépendance à GTK : ce module doit rester testable seul.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

APP = "Promptux"
ANCIEN_APP = "prompteur"   # dossier de configuration de l'ancien nom

DEFAULTS: dict = {
    # --- géométrie (mémorisée par taille de zone utile) ---
    "geometrie": {},          # {"1280x680": [x, y, largeur, hauteur]}
    "ecran": "",              # nom de l'écran ; vide = principal
    "ancre_bas": 160,         # px entre le bord bas et la ligne de lecture
    "police": 28,             # px
    "interligne": 1.55,
    "marge_x": 28,
    # --- couleurs ---
    "couleur_texte": "#F2F2F2",
    "couleur_titre": "#FFB86B",
    "couleur_fond": "#0B0B0D",
    "opacite_fond": 0.92,
    "fondu_haut": 40,
    "fondu_bas": 24,
    # --- lecture ---
    "vitesse": 55,            # px/s
    "compte_a_rebours": 3,
    "pause_survol": False,
    "commandes": "survol",    # survol | toujours | jamais
    "progression": False,
    "miroir": False,
    # --- voix ---
    "voix": True,
    "source_audio": "",       # nom de source PulseAudio ; vide = défaut
    "marge_db": 10,
    "maintien_ms": 450,
    "hysteresis_db": 4,
    # --- divers ---
    "verrou": False,
    "dossier_scripts": "",   # vide = ~/Documents/promptux
    "dernier_script": "",
    "positions": {},          # {"chemin": index de ligne}
    "panneau_position": 260,  # largeur de l'explorateur dans l'éditeur
    "dossiers_masques": [],   # dossiers cachés de l'affichage, présents sur le disque
    "fichiers_masques": [],   # scripts cachés de l'affichage, présents sur le disque
}

# Bornes des valeurs numériques : (min, max). Les autres sont laissées telles quelles.
RANGES: dict = {
    "ancre_bas": (90, 560),
    "police": (18, 64),
    "interligne": (1.2, 2.0),
    "marge_x": (12, 80),
    "opacite_fond": (0.55, 1.0),
    "fondu_haut": (0, 120),
    "fondu_bas": (0, 80),
    "vitesse": (10, 200),
    "compte_a_rebours": (0, 10),
    "marge_db": (6, 18),
    "maintien_ms": (200, 900),
    "hysteresis_db": (2, 8),
    "panneau_position": (140, 600),
}

COULEURS = ("couleur_texte", "couleur_titre", "couleur_fond")
CHOIX = {
    "commandes": ("survol", "toujours", "jamais"),
}


def _base_config() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config"))


def config_dir() -> Path:
    return _base_config() / APP.lower()


def config_file() -> Path:
    return config_dir() / "reglages.json"


def ancien_config_file() -> Path:
    """Réglages de l'ancien nom, lus une fois pour ne pas les perdre."""
    return _base_config() / ANCIEN_APP / "reglages.json"


def script_dir() -> Path:
    return Path.home() / "Documents" / APP.lower()


def dernier_script_file() -> Path:
    return config_dir() / "dernier.md"


# ---------------------------------------------------------------- validation

def _hex_ok(valeur: str) -> bool:
    if not isinstance(valeur, str) or not valeur.startswith("#"):
        return False
    corps = valeur[1:]
    if len(corps) not in (6, 8):
        return False
    try:
        int(corps, 16)
    except ValueError:
        return False
    return True


def valider(conf: dict) -> dict:
    """Ramène une configuration quelconque dans un état sûr et complet."""
    out = dict(DEFAULTS)
    for cle, defaut in DEFAULTS.items():
        if cle in conf:
            out[cle] = conf[cle]

    for cle, (bas, haut) in RANGES.items():
        try:
            valeur = float(out[cle])
        except (TypeError, ValueError):
            valeur = float(DEFAULTS[cle])
        if cle in ("interligne", "opacite_fond"):
            out[cle] = max(bas, min(haut, valeur))
        else:
            out[cle] = int(round(max(bas, min(haut, valeur))))

    for cle in COULEURS:
        if not _hex_ok(out.get(cle)):
            out[cle] = DEFAULTS[cle]

    for cle, valeurs in CHOIX.items():
        if out.get(cle) not in valeurs:
            out[cle] = DEFAULTS[cle]

    for cle in ("voix", "pause_survol", "progression", "miroir", "verrou"):
        out[cle] = bool(out.get(cle))

    for cle in ("ecran", "source_audio", "dernier_script", "dossier_scripts"):
        if not isinstance(out.get(cle), str):
            out[cle] = ""

    # Les dictionnaires par défaut sont partagés : on les copie, sinon une
    # géométrie mémorisée fuirait d'une configuration à l'autre.
    out["geometrie"] = dict(out["geometrie"]) if isinstance(out.get("geometrie"), dict) else {}
    out["positions"] = dict(out["positions"]) if isinstance(out.get("positions"), dict) else {}
    for cle in ("dossiers_masques", "fichiers_masques"):
        masques = out.get(cle)
        out[cle] = ([str(m) for m in masques if isinstance(m, str)]
                    if isinstance(masques, list) else [])
    return out


def charger(chemin: Path | None = None) -> dict:
    if chemin is None:
        chemin = config_file()
        # Migration douce : au premier lancement sous le nouveau nom, on relit
        # les réglages de l'ancien dossier. La première sauvegarde créera le
        # fichier au nouvel emplacement, sans copie intermédiaire.
        if not chemin.is_file() and ancien_config_file().is_file():
            chemin = ancien_config_file()
    try:
        with open(chemin, encoding="utf-8") as f:
            brut = json.load(f)
        if not isinstance(brut, dict):
            brut = {}
    except (OSError, ValueError):
        brut = {}
    return valider(brut)


def sauver(conf: dict, chemin: Path | None = None) -> bool:
    """Écriture atomique : jamais de fichier à moitié écrit."""
    chemin = chemin or config_file()
    try:
        chemin.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=str(chemin.parent), prefix=".reglages-", suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(conf, f, ensure_ascii=False, indent=2)
        os.replace(tmp, chemin)
        return True
    except OSError:
        return False


# ---------------------------------------------------------------- géométrie

def cle_ecran(largeur: int, hauteur: int) -> str:
    return f"{int(largeur)}x{int(hauteur)}"


def geometrie_pour(conf: dict, zone) -> list[int]:
    """Géométrie du bandeau pour une zone utile (x, y, largeur, hauteur).

    Sans géométrie mémorisée, place le bandeau juste au-dessus du panneau,
    centré, à la taille du preset M.
    """
    zx, zy, zw, zh = (int(v) for v in zone)
    memorisee = conf.get("geometrie", {}).get(cle_ecran(zw, zh))
    if isinstance(memorisee, list) and len(memorisee) == 4:
        x, y, w, h = (int(v) for v in memorisee)
        w = max(480, min(zw, w))
        h = max(140, min(zh, h))
        x = max(zx, min(zx + zw - w, x))
        y = max(zy, min(zy + zh - h, y))
        return [x, y, w, h]

    w = min(900, int(zw * 0.70))
    h = min(250, max(140, int(zh * 0.36)))
    x = zx + (zw - w) // 2
    y = zy + zh - h
    return [x, y, w, h]


def memoriser_geometrie(conf: dict, zone, rect) -> None:
    zw, zh = int(zone[2]), int(zone[3])
    conf.setdefault("geometrie", {})[cle_ecran(zw, zh)] = [int(v) for v in rect]


# ---------------------------------------------------------------- positions

def borner_ligne(ligne, total: int) -> int:
    """Ramène un index de ligne dans [0, total - 1] (0 si le texte est vide)."""
    try:
        valeur = int(ligne)
    except (TypeError, ValueError):
        return 0
    return max(0, min(total - 1, valeur)) if total > 0 else 0


def ligne_pour(conf: dict, chemin: str, total: int) -> int:
    """Ligne mémorisée pour un script, bornée au nombre de lignes du texte."""
    positions = conf.get("positions", {})
    brut = positions.get(str(chemin), 0) if isinstance(positions, dict) else 0
    return borner_ligne(brut, total)


def positions_avec_ligne(positions: dict, chemin: str, ligne: int, total: int) -> dict:
    """Copie `positions` en y inscrivant la ligne courante du script."""
    out = dict(positions) if isinstance(positions, dict) else {}
    if chemin:
        out[str(chemin)] = borner_ligne(ligne, total)
    return out

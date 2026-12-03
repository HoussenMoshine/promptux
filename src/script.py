"""Lecture du script, découpage en lignes typées et sections.

Aucune dépendance à GTK.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

MOTS_PAR_MINUTE = 140
EXTENSIONS = (".md", ".txt")

# Un titre commence par # ou ## suivi d'un espace.
_TITRE = re.compile(r"^(#{1,3})\s+(.*)$")


def decouper(texte: str) -> list[dict]:
    """Transforme le texte brut en lignes typées.

    Chaque entrée : {"texte": str, "type": "titre"|"corps"|"vide",
                     "niveau": int (titres), "index": int (index source)}
    """
    lignes: list[dict] = []
    for i, brute in enumerate(texte.splitlines()):
        contenu = brute.rstrip()
        if not contenu.strip():
            lignes.append({"texte": "", "type": "vide", "index": i})
            continue
        m = _TITRE.match(contenu.strip())
        if m:
            lignes.append({
                "texte": m.group(2).strip(),
                "type": "titre",
                "niveau": len(m.group(1)),
                "index": i,
            })
        else:
            texte = contenu.strip()
            if texte.startswith(("- ", "* ", "• ")):
                lignes.append({"texte": texte[2:].strip(), "type": "liste", "index": i})
            elif texte.startswith("> "):
                lignes.append({"texte": texte[2:].strip(), "type": "citation", "index": i})
            else:
                lignes.append({"texte": texte, "type": "corps", "index": i})
    return lignes


def sections(lignes: list[dict]) -> list[tuple[str, int]]:
    """Liste (titre, index de la ligne dans `lignes`) des titres."""
    return [(l["texte"], i) for i, l in enumerate(lignes) if l["type"] == "titre"]


def statistiques(texte: str) -> tuple[int, float]:
    """(nombre de mots, durée estimée en minutes)."""
    mots = len(texte.split())
    return mots, mots / MOTS_PAR_MINUTE if mots else 0.0


def lire(chemin: str | Path) -> str:
    return Path(chemin).read_text(encoding="utf-8", errors="replace")


def ecrire(chemin: str | Path, texte: str) -> bool:
    chemin = Path(chemin)
    try:
        chemin.parent.mkdir(parents=True, exist_ok=True)
        tmp = chemin.with_suffix(chemin.suffix + ".tmp")
        tmp.write_text(texte, encoding="utf-8")
        tmp.replace(chemin)
        return True
    except OSError:
        return False


def lister(dossier: str | Path, recursif: bool = True) -> list[Path]:
    """Scripts du dossier (*.md, *.txt), du plus récent au plus ancien.

    En mode récursif, les sous-dossiers sont inclus : l'éditeur ressemble
    ainsi à un petit explorateur de fichiers.
    """
    dossier = Path(dossier)
    if not dossier.is_dir():
        return []
    motif = "**/*" if recursif else "*"
    fichiers = [
        p for p in dossier.glob(motif)
        if p.is_file() and p.suffix.lower() in EXTENSIONS
    ]
    return sorted(fichiers, key=lambda p: p.stat().st_mtime, reverse=True)


# -------------------------------------------------------------- explorateur
# Toutes les opérations de fichiers utiles à l'explorateur sont ici, sans GTK :
# elles peuvent être testées et réutilisées par l'éditeur.

def _propre(nom) -> str:
    """Nom de fichier sûr : ni séparateur de chemin, ni caractère de contrôle."""
    texte = "".join(c for c in str(nom).strip()
                    if c.isprintable() and c not in "/\\")
    return texte.strip(" .")[:120]


def sous(dossier, chemin) -> bool:
    """Vrai si `chemin` est strictement à l'intérieur de `dossier`.

    Sert de garde-fou : l'explorateur n'agit jamais sur la racine ni sur un
    chemin qui sortirait du dossier des scripts (lien symbolique, `..`, …).
    """
    try:
        racine = Path(dossier).resolve()
        cible = Path(chemin).resolve()
        return cible != racine and racine in cible.parents
    except (OSError, ValueError):
        return False


def est_masque(chemin, masques=()) -> bool:
    """Vrai si le chemin figure dans la liste des dossiers masqués."""
    if not masques:
        return False
    try:
        cible = Path(chemin).resolve()
    except OSError:
        cible = Path(chemin)
    for masque in masques:
        try:
            if Path(masque).resolve() == cible:
                return True
        except OSError:
            continue
    return False


def nettoyer_masques(masques, dossier) -> list[str]:
    """Conserve seulement les masques situés dans le dossier des scripts."""
    return [str(m) for m in masques
            if isinstance(m, str) and sous(dossier, Path(m))]


def masques_valides(masques, dossier) -> list[str]:
    """Masques encore utiles : dans le dossier et toujours présents sur le disque.

    Un masque dont la cible a été supprimée ou déplacée ailleurs ne doit ni
    compter dans le badge « masqué(s) », ni rester dans les réglages : il
    ferait croire à un élément caché qui n'existe plus.
    """
    sortie = []
    for masque in masques or ():
        if not isinstance(masque, str):
            continue
        try:
            chemin = Path(masque)
            if chemin.exists() and sous(dossier, chemin):
                sortie.append(masque)
        except (OSError, ValueError):
            continue
    return sortie


def lister_enfants(dossier, masques=()):
    """(sous-dossiers, scripts) du dossier, triés ; dossiers d'abord.

    Les dossiers de `masques` sont écartés de l'affichage seulement : leurs
    fichiers restent intacts sur le disque.
    """
    dossier = Path(dossier)
    dossiers, fichiers = [], []
    try:
        entrees = list(dossier.iterdir())
    except OSError:
        return [], []
    for entree in entrees:
        if entree.name.startswith(".") or est_masque(entree, masques):
            continue
        try:
            if entree.is_dir():
                dossiers.append(entree)
            elif entree.is_file() and entree.suffix.lower() in EXTENSIONS:
                fichiers.append(entree)
        except OSError:
            continue
    cle = lambda p: p.name.casefold()
    return sorted(dossiers, key=cle), sorted(fichiers, key=cle)


def nom_unique(dossier, nom: str) -> Path:
    """Premier chemin libre dans `dossier`, avec suffixe -2, -3… si besoin."""
    dossier = Path(dossier)
    nom = _propre(nom) or "sans-titre"
    if Path(nom).suffix.lower() not in EXTENSIONS:
        nom += ".md"
    chemin = dossier / nom
    compteur = 2
    while chemin.exists():
        base = Path(nom)
        chemin = dossier / f"{base.stem}-{compteur}{base.suffix}"
        compteur += 1
    return chemin


def creer_script(dossier, nom: str) -> Path | None:
    chemin = nom_unique(dossier, nom)
    return chemin if ecrire(chemin, "# Nouveau script\n\n") else None


def creer_dossier(parent, nom: str) -> Path | None:
    parent = Path(parent)
    if "/" in str(nom) or "\\" in str(nom):
        return None
    nom = _propre(nom)
    if not parent.is_dir() or not nom or not sous(parent, parent / nom):
        return None
    chemin = parent / nom
    if chemin.exists():
        return None
    try:
        chemin.mkdir(parents=True)
        return chemin
    except OSError:
        return None


def renommer(chemin, nouveau_nom: str) -> Path | None:
    chemin = Path(chemin)
    if "/" in str(nouveau_nom) or "\\" in str(nouveau_nom):
        return None
    nom = _propre(nouveau_nom)
    if not nom or not chemin.parent.is_dir() or not chemin.exists():
        return None
    cible = chemin.parent / nom
    if cible == chemin or cible.exists():
        return None
    try:
        chemin.rename(cible)
        return cible
    except OSError:
        return None


def supprimer(chemin) -> bool:
    """Supprime un fichier ou un dossier avec tout son contenu."""
    chemin = Path(chemin)
    try:
        if chemin.is_dir():
            shutil.rmtree(chemin)
        elif chemin.is_file() or chemin.is_symlink():
            chemin.unlink()
        else:
            return False
        return True
    except OSError:
        return False


def dupliquer(chemin) -> Path | None:
    chemin = Path(chemin)
    if not chemin.is_file():
        return None
    cible = nom_unique(chemin.parent, f"{chemin.stem}-copie{chemin.suffix}")
    try:
        shutil.copy2(chemin, cible)
        return cible
    except OSError:
        return None


def compter(dossier) -> int:
    """Nombre de scripts .md/.txt dans un dossier, récursivement."""
    try:
        return sum(1 for p in Path(dossier).rglob("*")
                   if p.is_file() and p.suffix.lower() in EXTENSIONS)
    except OSError:
        return 0

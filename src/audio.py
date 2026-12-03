"""Détection de parole par énergie, sans reconnaissance de mots.

Deux couches :
  - `Detecteur` : logique pure (niveaux → « parle / silence »), testable sans micro.
  - `Micro`     : lance `arecord` et rend les blocs de 100 ms prêts à analyser.

Aucune dépendance à GTK ni à numpy.
"""
from __future__ import annotations

import array
import math
import os
import shutil
import subprocess
from collections import deque

TAUX = 16000
BLOC_MS = 100
BLOC_ECHANTILLONS = TAUX * BLOC_MS // 1000      # 1600
BLOC_OCTETS = BLOC_ECHANTILLONS * 2             # 3200

# Planchers et plafonds du seuil, en unités de niveau (0..1 sur -60..0 dBFS).
SEUIL_PLANCHER = 0.15       # ~-51 dBFS : en dessous, on déclenche sur tout
SEUIL_PLAFOND = 0.90        # ~-6 dBFS

# Une échelle de 60 dB : +10 dB = +0,1667 sur le niveau.
DB_VERS_NIVEAU = 1.0 / 60.0


def niveau_depuis_rms(rms: float) -> float:
    """RMS normalisé (-1..1) → niveau 0..1 sur une échelle -60..0 dBFS."""
    db = 20.0 * math.log10(max(abs(rms), 1e-9))
    return max(0.0, min(1.0, (db + 60.0) / 60.0))


def rms_depuis_octets(buf: bytes) -> float:
    """RMS d'un bloc PCM 16 bits signé petit-boutiste, normalisé -1..1."""
    echantillons = array.array("h")
    echantillons.frombytes(buf[: len(buf) - (len(buf) % 2)])
    if not echantillons:
        return 0.0
    somme = 0
    for v in echantillons:
        somme += v * v
    return math.sqrt(somme / len(echantillons)) / 32768.0


def niveau_depuis_octets(buf: bytes) -> float:
    """Niveau 0..1 directement depuis un bloc PCM 16 bits."""
    return niveau_depuis_rms(rms_depuis_octets(buf))


class Detecteur:
    """Décide si l'on parle, à partir d'une suite de niveaux.

    - bruit de fond suivi en continu (percentile 20 sur une fenêtre glissante) ;
    - seuil d'ouverture = bruit + marge, borné ;
    - seuil de fermeture plus bas (hystérésis) ;
    - maintien : on reste « parle » quelques centaines de ms après le dernier son.
    """

    def __init__(self, marge_db: float = 10.0, maintien_ms: int = 450,
                 hysteresis_db: float = 4.0, fenetre_s: float = 10.0):
        self.marge_db = float(marge_db)
        self.maintien = int(maintien_ms) / 1000.0
        self.hysteresis = float(hysteresis_db) * DB_VERS_NIVEAU
        self._historique: deque[float] = deque(maxlen=max(10, int(fenetre_s * 1000 / BLOC_MS)))

        self.niveau = 0.0            # niveau lissé, pour la jauge
        self.parle = False
        self.bruit = SEUIL_PLANCHER
        self.seuil_ouvre = SEUIL_PLANCHER + 10 * DB_VERS_NIVEAU
        self.seuil_ferme = self.seuil_ouvre - self.hysteresis
        self._dernier_fort = 0.0
        self._t0: float | None = None

    # ---------------------------------------------------------------- réglages
    def regler(self, marge_db: float | None = None, maintien_ms: int | None = None,
               hysteresis_db: float | None = None) -> None:
        if marge_db is not None:
            self.marge_db = float(marge_db)
        if maintien_ms is not None:
            self.maintien = int(maintien_ms) / 1000.0
        if hysteresis_db is not None:
            self.hysteresis = float(hysteresis_db) * DB_VERS_NIVEAU

    # ---------------------------------------------------------------- logique
    def traiter(self, niveau: float, t: float) -> bool:
        """Met à jour l'état et renvoie `parle`."""
        if self._t0 is None:
            self._t0 = t

        # Attaque immédiate, retombée lente : la jauge ne clignote pas.
        self.niveau = niveau if niveau > self.niveau else self.niveau * 0.85 + niveau * 0.15

        self._historique.append(niveau)
        self.bruit = self._percentile_bas()

        marge = self.marge_db * DB_VERS_NIVEAU
        ouvre = max(SEUIL_PLANCHER, min(SEUIL_PLAFOND, self.bruit + marge))
        self.seuil_ouvre = ouvre
        self.seuil_ferme = max(SEUIL_PLANCHER, ouvre - self.hysteresis)

        # Les décisions se prennent sur le niveau brut : le lissage ne sert
        # qu'à l'affichage, sinon le maintien serait plus long qu'annoncé.
        if niveau >= ouvre:
            self._dernier_fort = t
            self.parle = True
        elif self.parle and niveau < self.seuil_ferme:
            if t - self._dernier_fort >= self.maintien:
                self.parle = False
        return self.parle

    def _percentile_bas(self) -> float:
        valeurs = sorted(self._historique)
        if len(valeurs) < 8:
            return max(SEUIL_PLANCHER, min(valeurs))
        rang = max(0, min(len(valeurs) - 1, int(len(valeurs) * 0.20)))
        return max(SEUIL_PLANCHER, valeurs[rang])

    def reinitialiser(self) -> None:
        self._historique.clear()
        self.parle = False
        self.niveau = 0.0
        self._dernier_fort = 0.0


def calibrer(niveaux: list[float], marge_db: float = 10.0) -> tuple[float, float, bool]:
    """À partir de niveaux mesurés en silence : (bruit, seuil proposé, trop bruyant)."""
    if not niveaux:
        raise ValueError("aucune mesure")
    valeurs = sorted(niveaux)
    bruit = valeurs[min(len(valeurs) - 1, int(len(valeurs) * 0.90))]
    seuil = bruit + marge_db * DB_VERS_NIVEAU
    trop_bruyant = bruit > 0.50          # au-dessus de ~-30 dBFS
    return bruit, max(SEUIL_PLANCHER, min(SEUIL_PLAFOND, seuil)), trop_bruyant


# --------------------------------------------------------------------- micro

def pulseaudio_disponible() -> bool:
    if not shutil.which("pactl"):
        return False
    try:
        r = subprocess.run(["pactl", "info"], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=3)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def lister_sources() -> list[tuple[str, str]]:
    """Sources d'entrée disponibles : [(nom technique, libellé lisible)]."""
    if not shutil.which("pactl"):
        return []
    try:
        r = subprocess.run(["pactl", "list", "short", "sources"],
                           capture_output=True, text=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return []
    sources = []
    for ligne in r.stdout.splitlines():
        champs = ligne.split("\t")
        if len(champs) < 2:
            continue
        nom = champs[1]
        if ".monitor" in nom:
            continue
        sources.append((nom, _joli_nom(nom)))
    return sources


def _joli_nom(nom: str) -> str:
    """alsa_input.usb-046d_0825_F5220DC0-02.mono-fallback → « 046d 0825 F5220DC0 »."""
    texte = nom
    for prefixe in ("alsa_input.", "alsa_output.", "usb-", "pci-", "platform-"):
        texte = texte.replace(prefixe, "")
    texte = texte.split(".")[0].replace("_", " ").replace("-", " ")
    return " ".join(texte.split())[:60] or nom


class Micro:
    """Flux `arecord` en 16 kHz mono, découpé en blocs de 100 ms."""

    def __init__(self, source: str = ""):
        self.source = source or ""
        self.proc: subprocess.Popen | None = None
        self.erreur = ""
        self._tampon = bytearray()

    @property
    def actif(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def demarrer(self) -> bool:
        self.arreter()
        if not shutil.which("arecord"):
            self.erreur = "arecord introuvable (paquet alsa-utils)"
            return False
        if pulseaudio_disponible():
            periph = "pulse"
            env = dict(os.environ)
            if self.source:
                env["PULSE_SOURCE"] = self.source
        else:
            periph = "default"
            env = dict(os.environ)
        cmd = ["arecord", "-q", "-D", periph, "-f", "S16_LE", "-r", str(TAUX),
               "-c", "1", "-t", "raw"]
        try:
            self.proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                bufsize=0, env=env, start_new_session=True)
        except OSError as e:
            self.erreur = str(e)
            self.proc = None
            return False
        self._tampon.clear()
        self.erreur = ""
        return True

    def fd(self) -> int | None:
        if self.proc is None or self.proc.stdout is None:
            return None
        return self.proc.stdout.fileno()

    def pomper(self) -> list[bytes]:
        """Lit ce qui est disponible et renvoie les blocs complets de 100 ms."""
        if self.proc is None or self.proc.stdout is None:
            return []
        blocs = []
        try:
            while True:
                morceau = os.read(self.proc.stdout.fileno(), 65536)
                if not morceau:
                    break
                self._tampon.extend(morceau)
                if len(morceau) < 65536:
                    break
        except (BlockingIOError, InterruptedError):
            pass
        except OSError:
            return []
        while len(self._tampon) >= BLOC_OCTETS:
            blocs.append(bytes(self._tampon[:BLOC_OCTETS]))
            del self._tampon[:BLOC_OCTETS]
        return blocs

    def arreter(self) -> None:
        proc, self.proc = self.proc, None
        if proc is None:
            return
        try:
            proc.terminate()
            proc.wait(timeout=1)
        except (OSError, subprocess.SubprocessError):
            try:
                proc.kill()
            except OSError:
                pass
        try:
            if proc.stdout:
                proc.stdout.close()
        except OSError:
            pass
        self._tampon.clear()

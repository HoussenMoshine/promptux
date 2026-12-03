#!/usr/bin/env python3
"""Point d'entrée de Promptux.

    promptux                  fenêtre principale (édition du script)
    promptux --bandeau [f]    bandeau seul, sur le script f
    promptux --test-audio     diagnostic du micro, sans interface
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

import audio
import config
import script as script_mod

VERSION = "1.0.0"

AIDE = f"""Promptux {VERSION}

  promptux                  fenêtre principale
  promptux --bandeau [f]    bandeau seul (f = fichier .md)
  promptux --test-audio     diagnostic du microphone
  promptux --version
"""


def _texte_par_defaut() -> str:
    return ("# Bienvenue\n\n"
            "Ceci est un script d'exemple.\n"
            "Le texte avance pendant que tu parles,\n"
            "et s'arrête quand tu te tais.\n\n"
            "Espace pour mettre en pause.\n"
            "Les bords du bandeau le redimensionnent.\n")


def lancer_bandeau(chemin: str | None) -> int:
    conf = config.charger()

    fichier = None
    if chemin:
        fichier = Path(chemin).expanduser()
    elif conf.get("dernier_script"):
        fichier = Path(conf["dernier_script"])
    elif config.dernier_script_file().is_file():
        fichier = config.dernier_script_file()

    texte = ""
    if fichier is not None and fichier.is_file():
        try:
            texte = script_mod.lire(fichier)
        except OSError:
            texte = ""
    if not texte.strip():
        texte = _texte_par_defaut()

    from bandeau import Bandeau

    def fermer(_bandeau):
        config.sauver(conf)
        Gtk.main_quit()

    bandeau = Bandeau(conf, script_mod.decouper(texte), str(fichier or ""),
                      on_fermer=fermer, on_sauver=lambda: config.sauver(conf))
    bandeau.show_all()
    bandeau.present()
    Gtk.main()
    return 0


def lancer_editeur() -> int:
    from editeur import Editeur

    conf = config.charger()
    editeur = Editeur(conf)
    editeur.show_all()
    Gtk.main()
    return 0


def tester_audio(secondes: float = 12.0) -> int:
    conf = config.charger()
    micro = audio.Micro(conf["source_audio"])
    if not micro.demarrer():
        print("Micro indisponible :", micro.erreur)
        return 1
    detecteur = audio.Detecteur(marge_db=conf["marge_db"], maintien_ms=conf["maintien_ms"],
                                hysteresis_db=conf["hysteresis_db"])
    print(f"Source : {conf['source_audio'] or 'par défaut'} — {secondes:.0f} s")
    print("niveau  bruit  seuil  parle")
    fin = time.monotonic() + secondes
    try:
        while time.monotonic() < fin:
            for bloc in micro.pomper():
                detecteur.traiter(audio.niveau_depuis_octets(bloc), time.monotonic())
            print(f"{detecteur.niveau:6.3f} {detecteur.bruit:6.3f} {detecteur.seuil_ouvre:6.3f}   "
                  f"{'PARLE' if detecteur.parle else '.....'}")
            time.sleep(0.2)
    except KeyboardInterrupt:
        pass
    finally:
        micro.arreter()
    return 0


def main() -> int:
    args = sys.argv[1:]
    if "--version" in args:
        print(f"promptux {VERSION}")
        return 0
    if "--help" in args or "-h" in args:
        print(AIDE)
        return 0
    if "--test-audio" in args:
        return tester_audio()
    if "--bandeau" in args:
        i = args.index("--bandeau")
        chemin = args[i + 1] if len(args) > i + 1 else None
        return lancer_bandeau(chemin)
    return lancer_editeur()


if __name__ == "__main__":
    sys.exit(main())

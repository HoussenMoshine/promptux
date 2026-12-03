"""Fenêtre du bandeau : sans décor, au-dessus de tout, pilotée par la voix."""
from __future__ import annotations

import time

import cairo
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

import audio
import config
import geometrie
import rendu
import script as script_mod

CADENCE_ACTIVE = 16
CADENCE_JAUGE = 40
CADENCE_REPOS = 120

CURSEURS = {
    "n": "n-resize", "s": "s-resize", "e": "e-resize", "w": "w-resize",
    "ne": "ne-resize", "nw": "nw-resize", "se": "se-resize", "sw": "sw-resize",
    "move": "move", "grab": "grab", "grabbing": "grabbing",
}

PAS_MOLETTE = 60
PAS_MOLETTE_FIN = 18
PAS_CLAVIER = 48
DIRECTION_LISSE = getattr(Gdk.ScrollDirection, "SMOOTH", None)

COULEUR_ALERTE = "#FF7A59"

# Tout ce qui se dessine par-dessus le texte. En « image propre », rien de tout
# cela n'est dessiné : il ne reste que le fond et le texte.
OVERLAYS = frozenset((
    "jauge", "progression", "defilement", "repere", "commandes",
    "actions", "grip", "compte", "coin", "messages", "verrou",
))

# Signatures (nom Gdk.keyval_name, Ctrl, Maj) réellement traitées par le
# dispatch clavier. Le garde-fou de _on_touche les lit, donc aucune touche
# active ne peut rester absente de l'aide sans être signalée par les tests.
TOUCHES_BANDEAU_CTRL = frozenset({
    ("Up", True, False), ("Down", True, False),
    ("Left", True, False), ("Right", True, False),
    ("1", True, False), ("2", True, False), ("3", True, False),
    ("l", True, False), ("L", True, False),
    ("q", True, False), ("Q", True, False),
    ("e", True, False), ("E", True, False),
})

TOUCHES_BANDEAU = frozenset({
    ("space", False, False),
    ("h", False, False), ("H", False, False),
    ("Up", False, False), ("Down", False, False),
    ("bracketleft", False, False), ("bracketright", False, False),
    ("Page_Down", False, False), ("Page_Up", False, False),
    ("Home", False, False), ("End", False, False),
    ("v", False, False), ("m", False, False),
    ("plus", False, False), ("equal", False, False), ("KP_Add", False, False),
    ("minus", False, False), ("KP_Subtract", False, False),
    *((str(i), False, False) for i in range(1, 10)),
    ("Escape", False, False),
})

GESTES_BANDEAU = frozenset({
    "clic", "glisser", "barre", "bords", "deplacer",
    "molette", "Maj+molette", "Ctrl+molette", "Ctrl+Maj+molette",
})


def image_propre(conf: dict) -> bool:
    """Vrai quand les réglages ne demandent que le texte à l'écran."""
    return conf.get("commandes") == "jamais" and not conf.get("progression")


def afficher_overlays(conf: dict, choix: bool | None = None) -> bool:
    """Décision d'affichage des HUD ; None suit les réglages, True/False force."""
    if choix is not None:
        return choix
    return not image_propre(conf)


def overlays_visibles(conf: dict, choix: bool | None = None) -> frozenset[str]:
    """Éléments de HUD à dessiner ; vide en image propre ou après H."""
    return OVERLAYS if afficher_overlays(conf, choix) else frozenset()


def compte_au_demarrage(ligne: int) -> bool:
    """Le compte à rebours ne joue que si aucune ligne n'a été restaurée."""
    return ligne <= 0


def bascule_pause(etat: str) -> tuple[str, bool]:
    """État suivant et vrai si la position doit être mémorisée."""
    if etat == "pause":
        return "lecture", False
    if etat in ("lecture", "compte"):
        return "pause", True
    return "lecture", False


def zones_actions_fixes(largeur: int, avec_editeur: bool = True) -> list[tuple]:
    """Zones des boutons fixes, identiques à rendu.dessiner_actions_fixes."""
    actions = [("editeur", largeur - 56), ("fermer", largeur - 30)]
    if not avec_editeur:
        actions = [("fermer", largeur - 30)]
    return [(x, 8, 22, 22, nom) for nom, x in actions]


class Bandeau(Gtk.Window):
    """La fenêtre du prompteur."""

    def __init__(self, conf: dict, lignes: list[dict], chemin: str = "",
                 on_fermer=None, on_sauver=None, on_editeur=None):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.conf = conf
        self.lignes = lignes
        self.chemin = chemin
        self.on_fermer = on_fermer
        self.on_sauver = on_sauver
        self.on_editeur = on_editeur

        self.set_title("Promptux")
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_resizable(True)
        self.set_accept_focus(True)
        self.set_focus_on_map(True)
        self.set_app_paintable(True)
        self.stick()

        ecran = self.get_screen()
        visuel = ecran.get_rgba_visual()
        if visuel is not None:
            self.set_visual(visuel)

        self.add_events(
            Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.ENTER_NOTIFY_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
            | Gdk.EventMask.SCROLL_MASK
        )

        # --- état de lecture ---
        self.offset = 0.0
        self.etat = "pret"          # pret | compte | lecture | pause | fini
        self.sections = script_mod.sections(lignes)
        self._fin_compte = 0.0
        self._dernier = time.monotonic()
        self._survol = False
        self._alpha_cmd = 0.0
        self._zones_cmd: list = []
        self._zones_fixes = zones_actions_fixes(900, bool(on_editeur))
        self._preset_courant = "M"
        self._curseur = ""
        self._glisse = None
        self._timer_id = 0
        self._reflow_id = 0
        self._message = ""
        self._message_fin = 0.0
        self._repere_fin = 0.0
        self._drapeau_verrou = conf.get("verrou", False)
        self._choix_overlays = None  # None = selon réglages, sinon H forcé
        self._region_verrou = None   # cache de la zone d'entrée en verrou
        self._barre = None      # géométrie de la barre de défilement (dessin)
        self._zone_barre = None # zones cliquables de la barre

        # --- audio ---
        self.micro: audio.Micro | None = None
        self._watch_id = 0
        self.detecteur = audio.Detecteur(
            marge_db=conf["marge_db"], maintien_ms=conf["maintien_ms"],
            hysteresis_db=conf["hysteresis_db"])
        self._micro_ok = False

        # --- rendu ---
        self.texte = rendu.TexteRendu(
            lignes, 900, conf["police"], conf["interligne"], conf["marge_x"],
            conf["couleur_texte"], conf["couleur_titre"])
        self._rect = [0, 0, 900, 250]

        self.connect("draw", self._on_draw)
        self.connect("key-press-event", self._on_touche)
        self.connect("button-press-event", self._on_press)
        self.connect("button-release-event", self._on_release)
        self.connect("motion-notify-event", self._on_motion)
        self.connect("enter-notify-event", self._on_enter)
        self.connect("leave-notify-event", self._on_leave)
        self.connect("scroll-event", self._on_scroll)
        self.connect("destroy", self._on_destroy)

        self.placer()
        self._reflow_maintenant()
        self._appliquer_verrou()
        self.demarrer_micro()

        # Reprendre là où la lecture s'est arrêtée, sans réafficher le
        # compte à rebours : le texte est déjà à la bonne ligne.
        ligne = config.ligne_pour(self.conf, self.chemin, len(self.texte.blocs)) \
            if self.chemin else 0
        self.relancer(compte=compte_au_demarrage(ligne))
        if ligne > 0:
            self._aller_ligne(ligne)
        self._timer_id = GLib.timeout_add(CADENCE_ACTIVE, self._boucle)

    # ------------------------------------------------------------- géométrie
    def _zone(self) -> list[int]:
        ecran = self.get_screen()
        nom = self.conf.get("ecran", "")
        if nom:
            for i in range(ecran.get_n_monitors()):
                m = ecran.get_monitor(i)
                if ecran.get_monitor_plug_name(m) == nom:
                    g = ecran.get_monitor_workarea(m)
                    return [g.x, g.y, g.width, g.height]
        m = ecran.get_primary_monitor()
        g = ecran.get_monitor_workarea(m)
        return [g.x, g.y, g.width, g.height]

    def placer(self, rect=None) -> None:
        zone = self._zone()
        rect = rect or config.geometrie_pour(self.conf, zone)
        self._rect = geometrie.borner(rect, zone)
        self.move(self._rect[0], self._rect[1])
        self.resize(self._rect[2], self._rect[3])

    def _appliquer(self, rect) -> None:
        zone = self._zone()
        nouveau = geometrie.borner(rect, zone)
        if nouveau == self._rect:
            return
        self._rect = nouveau
        self.move(nouveau[0], nouveau[1])
        self.resize(nouveau[2], nouveau[3])
        self._reflow()

    def _reflow(self) -> None:
        """Reconstruit la mise en page du texte après un changement de largeur."""
        if self._reflow_id:
            GLib.source_remove(self._reflow_id)
        self._reflow_id = GLib.timeout_add(110, self._reflow_maintenant)

    def _reflow_maintenant(self):
        self._reflow_id = 0
        index = self._ligne_courante()
        largeur = max(200, self._rect[2])
        self.texte = rendu.TexteRendu(
            self.lignes, largeur, self.conf["police"], self.conf["interligne"],
            self.conf["marge_x"], self.conf["couleur_texte"], self.conf["couleur_titre"])
        self._aller_ligne(index)
        self.queue_draw()
        return False

    # ---------------------------------------------------------------- lecture
    def _ancre(self) -> int:
        return geometrie.ancre_effective(self.conf["ancre_bas"], self._rect[3])

    def _ligne_courante(self) -> int:
        return geometrie.ligne_courante(self.texte.blocs, self.offset)

    def _aller_ligne(self, index: int) -> None:
        if not self.texte.blocs:
            self.offset = 0.0
            return
        index = max(0, min(len(self.texte.blocs) - 1, index))
        self.offset = max(0.0, self.texte.blocs[index]["y"])

    def relancer(self, compte: bool = True) -> None:
        self.offset = 0.0
        self.etat = "compte" if compte and self.conf["compte_a_rebours"] > 0 else "lecture"
        self._fin_compte = time.monotonic() + max(0, int(self.conf["compte_a_rebours"]))
        self.detecteur.reinitialiser()

    def basculer_pause(self) -> None:
        self.etat, sauvegarder = bascule_pause(self.etat)
        if sauvegarder:
            self._sauver_position()
        self.queue_draw()

    def _sauver_position(self) -> None:
        """Mémorise la ligne courante dès la pause, pas seulement à la fermeture."""
        if not self.chemin:
            return
        self.conf["positions"] = config.positions_avec_ligne(
            self.conf.get("positions", {}), self.chemin,
            self._ligne_courante(), len(self.texte.blocs))
        if self.on_sauver:
            self.on_sauver()

    def _definir_offset(self, valeur: float, manuel: bool = False) -> None:
        """Positionne le défilement. Un geste manuel met la lecture en pause :
        sinon la voix reprendrait immédiatement le contrôle de la position."""
        self.offset = geometrie.borner_offset(valeur, self.texte.offset_max(self._ancre()))
        if manuel and self.etat in ("lecture", "compte"):
            self.etat = "pause"
            self._sauver_position()
            self._afficher("Défilement manuel · Espace pour reprendre", 2.5)
        self._dernier = time.monotonic()
        self.queue_draw()

    def avancer_de(self, pixels: float) -> None:
        self._definir_offset(self.offset + pixels, manuel=True)

    def _offset_barre(self, y: float) -> float:
        """Convertit une position verticale de la barre en défilement."""
        if not self._barre:
            return self.offset
        y0, long, taille = self._barre["y0"], self._barre["long"], self._barre["taille"]
        fraction = (y - y0 - taille / 2) / max(1.0, long - taille)
        return max(0.0, min(1.0, fraction)) * self.texte.offset_max(self._ancre())

    def aller_section(self, index: int) -> None:
        if not self.sections:
            return
        index = max(0, min(len(self.sections) - 1, index))
        titre, ligne = self.sections[index]
        self._aller_ligne(ligne)
        self._afficher(f"{index + 1}. {titre}", 2.5)
        self.queue_draw()

    def section_suivante(self, pas: int) -> None:
        if not self.sections:
            return
        courante = -1
        for i, (_titre, ligne) in enumerate(self.sections):
            if self.texte.y_ligne(ligne) <= self.offset + 2:
                courante = i
        self.aller_section(courante + pas)

    def _afficher(self, texte: str, duree: float = 2.0) -> None:
        self._message = texte
        self._message_fin = time.monotonic() + duree

    # ------------------------------------------------------------------ audio
    def demarrer_micro(self) -> None:
        self.arreter_micro()
        if not self.conf["voix"]:
            return
        self.micro = audio.Micro(self.conf["source_audio"])
        if not self.micro.demarrer():
            self._micro_ok = False
            self._afficher(f"Micro indisponible — {self.micro.erreur or 'défilement fixe'}", 6)
            return
        fd = self.micro.fd()
        if fd is None:
            self._micro_ok = False
            return
        self._micro_ok = True
        self._watch_id = GLib.io_add_watch(fd, GLib.PRIORITY_DEFAULT,
                                           GLib.IOCondition.IN, self._on_audio)

    def arreter_micro(self) -> None:
        if self._watch_id:
            GLib.source_remove(self._watch_id)
            self._watch_id = 0
        if self.micro is not None:
            self.micro.arreter()
            self.micro = None
        self._micro_ok = False

    def _on_audio(self, _fd, _cond):
        if self.micro is None:
            return False
        blocs = self.micro.pomper()
        if not blocs and not self.micro.actif:
            self._micro_ok = False
            self._afficher("Micro perdu — défilement à vitesse fixe", 6)
            self.micro = None
            return False
        maintenant = time.monotonic()
        for bloc in blocs:
            niveau = audio.niveau_depuis_octets(bloc)
            self.detecteur.traiter(niveau, maintenant)
        return True

    # ------------------------------------------------------------------ boucle
    def _en_mouvement(self) -> bool:
        if self.etat == "compte":
            return True
        if self.etat != "lecture":
            return False
        if self.conf["pause_survol"] and self._survol:
            return False
        if not self.conf["voix"] or not self._micro_ok:
            return True
        return self.detecteur.parle

    def _boucle(self):
        self._timer_id = 0
        maintenant = time.monotonic()
        dt = min(0.12, maintenant - self._dernier)
        self._dernier = maintenant

        if self.etat == "compte" and maintenant >= self._fin_compte:
            self.etat = "lecture"

        if self._en_mouvement() and self.etat in ("lecture", "compte"):
            if self.etat == "lecture":
                self.offset += self.conf["vitesse"] * dt
                limite = self.texte.offset_max(self._ancre())
                if self.offset >= limite:
                    self.offset = limite
                    self.etat = "fini"

        if afficher_overlays(self.conf, self._choix_overlays):
            cible = 1.0 if (self._survol or self.conf["commandes"] == "toujours") \
                and self.conf["commandes"] != "jamais" else 0.0
        else:
            cible = 0.0
        self._alpha_cmd += (cible - self._alpha_cmd) * 0.22
        if abs(cible - self._alpha_cmd) < 0.01:
            self._alpha_cmd = cible

        if self.etat in ("compte",) or self._en_mouvement():
            intervalle = CADENCE_ACTIVE
        elif self._micro_ok or self._alpha_cmd > 0.01:
            intervalle = CADENCE_JAUGE
        else:
            intervalle = CADENCE_REPOS

        self.queue_draw()
        self._timer_id = GLib.timeout_add(intervalle, self._boucle)
        return False

    # ------------------------------------------------------------------ dessin
    def _on_draw(self, _widget, cr):
        w = self.get_allocated_width()
        h = self.get_allocated_height()
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)

        conf = self.conf
        rendu.dessiner_fond(cr, w, h, conf["couleur_fond"], conf["opacite_fond"], 18.0)

        ancre = self._ancre()
        self.texte.dessiner(cr, h, self.offset, ancre, bool(conf["miroir"]))
        rendu.dessiner_fondus(cr, w, h, conf["couleur_fond"], conf["opacite_fond"],
                              conf["fondu_haut"], conf["fondu_bas"])

        maintenant = time.monotonic()
        overlays = overlays_visibles(self.conf, self._choix_overlays)
        self._barre = None
        self._zone_barre = None
        self._zones_cmd = []

        if "jauge" in overlays and self._micro_ok:
            rendu.dessiner_jauge(cr, w, self.detecteur.niveau,
                                 self.detecteur.parle, conf["couleur_texte"])

        limite = self.texte.offset_max(ancre)
        if "progression" in overlays and conf["progression"]:
            rendu.dessiner_progression(cr, w, h, self.offset / limite if limite else 0,
                                       conf["couleur_titre"])

        # Barre de défilement : repère visuel + poignée à attraper.
        if "defilement" in overlays and self.texte.hauteur > h + 20 and limite > 0:
            visibilite = min(1.0, h / max(h, self.texte.hauteur))
            self._barre = rendu.dessiner_defilement(
                cr, w, h, self.offset, limite, visibilite, conf["couleur_titre"])
            if self._barre:
                b = self._barre
                y = b["y0"] + (self.offset / limite) * (b["long"] - b["taille"])
                self._zone_barre = (b["x"] - 4, y, 12, b["taille"])

        if "repere" in overlays and maintenant < self._repere_fin:
            zone = self._zone()
            x_cam = geometrie.camera_x(zone, 0.5) - self._rect[0]
            rendu.dessiner_repere(cr, w, h, x_cam, conf["couleur_titre"],
                                  min(1.0, self._repere_fin - maintenant))

        if "commandes" in overlays:
            self._zones_cmd = rendu.dessiner_commandes(
                cr, w, h, self.etat in ("lecture", "compte"),
                int(conf["vitesse"]), self._alpha_cmd,
                conf["couleur_texte"], conf["couleur_fond"])

        # Boutons fixes : ✕ et éditeur restent cliquables même verrouillé.
        self._zones_fixes = zones_actions_fixes(w, bool(self.on_editeur))
        if "actions" in overlays:
            self._zones_fixes = rendu.dessiner_actions_fixes(
                cr, w, h, 0.9 if self._survol else 0.5, conf["couleur_texte"],
                bool(self.on_editeur))
        self._appliquer_verrou()
        if "grip" in overlays:
            rendu.dessiner_grip(cr, w, h, 1.0 if self._survol else 0.6, conf["couleur_texte"])

        if "compte" in overlays and self.etat == "compte":
            reste = self._fin_compte - maintenant
            if reste > 0:
                rendu.dessiner_compte(cr, w, h, int(reste + 0.999), conf["couleur_titre"])

        if "coin" in overlays and self._alpha_cmd > 0.05:
            etat = {"pret": "prêt", "compte": "départ", "lecture": "lecture",
                    "pause": "pause", "fini": "fin"}.get(self.etat, self.etat)
            voix = ""
            if conf["voix"]:
                voix = " · voix" if self._micro_ok else " · sans micro"
            else:
                voix = " · voix OFF"
            ligne = self._ligne_courante() + 1
            total = len(self.texte.blocs)
            rendu.dessiner_texte_coin(
                cr, 10, h - 18,
                f"{etat}{voix} · {int(conf['vitesse'])} px/s · ligne {ligne}/{total}",
                conf["couleur_texte"], 0.45 * self._alpha_cmd, 11)

        # Témoin de verrou persistant : pas un message qui s'efface.
        if "verrou" in overlays and self._drapeau_verrou:
            rendu.dessiner_texte_coin(cr, 10, h - 36, "Verrouillé · clics traversants",
                                      conf["couleur_titre"], 0.9, 12)

        if "messages" in overlays and self._message and maintenant < self._message_fin:
            rendu.dessiner_texte_coin(cr, 10, 14, self._message, COULEUR_ALERTE,
                                      min(1.0, self._message_fin - maintenant), 12)
        return False

    # ------------------------------------------------------------------ souris
    def _on_enter(self, *_a):
        self._survol = True
        return False

    def _on_leave(self, *_a):
        self._survol = False
        self._appliquer_curseur("")
        return False

    def _appliquer_curseur(self, nom: str) -> None:
        if nom == self._curseur:
            return
        self._curseur = nom
        if not nom:
            self.get_window().set_cursor(None)
            return
        try:
            curseur = Gdk.Cursor.new_from_name(self.get_display(), CURSEURS.get(nom, "default"))
            self.get_window().set_cursor(curseur)
        except (TypeError, GLib.Error):
            pass

    def _on_press(self, _widget, event):
        x, y = event.x, event.y
        largeur = self.get_allocated_width()
        hauteur = self.get_allocated_height()

        if self._drapeau_verrou:
            # Seuls ✕ et l'éditeur acceptent le clic ; le reste traverse.
            for (bx, by, bw, bh, action) in self._zones_fixes:
                if action in ("fermer", "editeur") \
                        and bx <= x <= bx + bw and by <= y <= by + bh:
                    self._action(action)
                    return True
            return False

        for (bx, by, bw, bh, action) in self._zones_fixes + self._zones_cmd:
            if bx <= x <= bx + bw and by <= y <= by + bh:
                self._action(action)
                return True

        if self._zone_barre:
            bx, by, bw, bh = self._zone_barre
            if bx - 5 <= x <= bx + bw + 5 and by - 4 <= y <= by + bh + 4:
                self._definir_offset(self._offset_barre(y), manuel=True)
                self._glisse = {"type": "barre", "origine_y": self._rect[1]}
                self.grab_add()
                return True

        # Les événements sont en coordonnées fenêtre : tester le rectangle
        # local, jamais self._rect qui est en coordonnées écran.
        bord = geometrie.bord_sous_pointeur([0, 0, largeur, hauteur], x, y)
        if bord:
            self._glisse = {"type": "resize", "bord": bord, "x": event.x_root,
                            "y": event.y_root, "rect": list(self._rect)}
            self.grab_add()
            return True

        if event.button == 2 or (event.state & Gdk.ModifierType.MOD1_MASK) or y < 14:
            self._glisse = {"type": "move", "x": event.x_root, "y": event.y_root,
                            "rect": list(self._rect)}
            self.grab_add()
            return True

        if event.button == 1:
            # Glisser le texte pour le faire défiler, comme dans un lecteur PDF.
            self._glisse = {"type": "scroll", "y": event.y_root,
                            "offset": self.offset}
            self.grab_add()
            self._appliquer_curseur("grabbing")
            return True
        return False

    def _on_motion(self, _widget, event):
        if self._glisse:
            if self._glisse["type"] == "scroll":
                dy = event.y_root - self._glisse["y"]
                self._definir_offset(self._glisse["offset"] - dy, manuel=True)
                return True
            if self._glisse["type"] == "barre":
                y = event.y_root - self._glisse["origine_y"]
                self._definir_offset(self._offset_barre(y), manuel=True)
                return True
            dx = event.x_root - self._glisse["x"]
            dy = event.y_root - self._glisse["y"]
            zone = self._zone()
            if self._glisse["type"] == "resize":
                rect = geometrie.redimensionner(self._glisse["rect"], self._glisse["bord"],
                                                dx, dy, zone)
            else:
                rect = geometrie.deplacer(self._glisse["rect"], dx, dy, zone)
            self._appliquer(rect)
            return True
        if not self._drapeau_verrou:
            largeur = self.get_allocated_width()
            hauteur = self.get_allocated_height()
            bord = geometrie.bord_sous_pointeur([0, 0, largeur, hauteur],
                                                event.x, event.y)
            if self._zone_barre:
                bx, by, bw, bh = self._zone_barre
                if bx - 5 <= event.x <= bx + bw + 5 and by - 4 <= event.y <= by + bh + 4:
                    self._appliquer_curseur("grab")
                    return False
            self._appliquer_curseur(bord or "")
        return False

    def _on_release(self, _widget, _event):
        glisse = self._glisse
        if not glisse:
            return False
        self._glisse = None
        try:
            self.grab_remove()
        except (TypeError, GLib.Error):
            pass
        if glisse["type"] in ("resize", "move"):
            zone = self._zone()
            self._appliquer(geometrie.aimanter(self._rect, zone))
            config.memoriser_geometrie(self.conf, zone, self._rect)
            if self.on_sauver:
                self.on_sauver()
        self._appliquer_curseur("")
        self.queue_draw()
        return True

    def _on_scroll(self, _widget, event):
        direction = event.direction
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        if ctrl:
            geste = "Ctrl+Maj+molette" if shift else "Ctrl+molette"
        else:
            geste = "Maj+molette" if shift else "molette"
        if geste not in GESTES_BANDEAU:
            return False
        if ctrl:
            pas = 20 if direction == Gdk.ScrollDirection.UP else -20
            if geste == "Ctrl+Maj+molette":
                self._redimensionner_clavier(0, pas)
            else:
                self._redimensionner_clavier(pas, 0)
            return True

        # Molette lisse (trackpad ou souris modernes) : `direction` vaut
        # SMOOTH_SCROLL et le sens est dans delta_y. Sans ce cas, un geste
        # vers le haut était traité comme un geste vers le bas.
        if DIRECTION_LISSE is not None and direction == DIRECTION_LISSE:
            pas = max(-120.0, min(120.0, event.delta_y * PAS_MOLETTE))
            if pas:
                self.avancer_de(pas)
            return True

        vers_haut = direction in (Gdk.ScrollDirection.UP, Gdk.ScrollDirection.LEFT)
        pas = PAS_MOLETTE_FIN if event.state & Gdk.ModifierType.SHIFT_MASK else PAS_MOLETTE
        self.avancer_de(-pas if vers_haut else pas)
        return True

    def _changer_vitesse(self, delta: int) -> None:
        self.conf["vitesse"] = max(10, min(200, int(self.conf["vitesse"]) + delta))
        self._afficher(f"Vitesse {int(self.conf['vitesse'])} px/s", 1.0)

    def _action(self, nom: str) -> None:
        if nom == "pause":
            self.basculer_pause()
        elif nom == "reculer":
            self.avancer_de(-90)
        elif nom == "avancer":
            self.avancer_de(90)
        elif nom == "moins":
            self._changer_vitesse(-5)
        elif nom == "plus":
            self._changer_vitesse(5)
        elif nom == "debut":
            self.relancer(compte=False)
        elif nom == "taille":
            self._cycle_preset()
        elif nom == "fermer":
            self.close()
        elif nom == "editeur":
            if self.on_editeur:
                self.on_editeur()
        self._dernier = time.monotonic()
        self.queue_draw()

    def _cycle_preset(self) -> None:
        noms = ("S", "M", "L")
        try:
            index = noms.index(self._preset_courant)
        except ValueError:
            index = 1
        self._preset(noms[(index + 1) % len(noms)])

    # -------------------------------------------------------------- clavier
    def _redimensionner_clavier(self, dw: int, dh: int) -> None:
        rect = list(self._rect)
        if dh:
            rect[1] -= dh
            rect[3] += dh
        if dw:
            rect[0] -= dw // 2
            rect[2] += dw
        self._appliquer(rect)
        zone = self._zone()
        config.memoriser_geometrie(self.conf, zone, self._rect)
        self._repere_fin = time.monotonic() + 2.0
        if self.on_sauver:
            self.on_sauver()

    def _on_touche(self, _widget, event):
        k = event.keyval
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)
        shift = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        nom = Gdk.keyval_name(k) or ""

        # Les modificateurs ne changent pas de keyval pour la plupart des
        # touches : la table est consultée en ignorant Maj, sauf qu'Échap et
        # les lettres majuscules gardent leur nom propre.
        if (nom, True if ctrl else False, False) not in (
                TOUCHES_BANDEAU_CTRL if ctrl else TOUCHES_BANDEAU):
            return False

        if ctrl:
            if nom == "Up":
                self._redimensionner_clavier(0, 20)
            elif nom == "Down":
                self._redimensionner_clavier(0, -20)
            elif nom == "Left":
                self._redimensionner_clavier(-40, 0)
            elif nom == "Right":
                self._redimensionner_clavier(40, 0)
            elif nom in ("1", "2", "3"):
                self._preset({"1": "S", "2": "M", "3": "L"}[nom])
            elif nom in ("l", "L"):
                self.conf["verrou"] = not self.conf["verrou"]
                self._drapeau_verrou = self.conf["verrou"]
                self._appliquer_verrou()
                self.queue_draw()
                if self.on_sauver:
                    self.on_sauver()
            elif nom in ("q", "Q"):
                self.close()
            elif nom in ("e", "E"):
                if self.on_editeur:
                    self.on_editeur()
            else:
                return False
            return True

        if k == Gdk.KEY_space:
            self.basculer_pause()
        elif k in (Gdk.KEY_h, Gdk.KEY_H):
            # Un seul raccourci pour tout masquer / tout rétablir.
            self._choix_overlays = not afficher_overlays(self.conf, self._choix_overlays)
            self._alpha_cmd = 0.0
        elif k in (Gdk.KEY_Up, Gdk.KEY_Down):
            sens = -1 if k == Gdk.KEY_Up else 1
            if shift:
                self._changer_vitesse(5 * sens)
            else:
                pas = max(PAS_CLAVIER, int(self.conf["police"]))
                self.avancer_de(pas * sens)
        elif k in (Gdk.KEY_bracketleft, Gdk.KEY_bracketright):
            self._changer_vitesse(-5 if k == Gdk.KEY_bracketleft else 5)
        elif k == Gdk.KEY_Page_Down:
            self.section_suivante(1)
        elif k == Gdk.KEY_Page_Up:
            self.section_suivante(-1)
        elif k == Gdk.KEY_Home:
            self.relancer()
        elif k == Gdk.KEY_End:
            self._definir_offset(self.texte.offset_max(self._ancre()), manuel=True)
        elif k == Gdk.KEY_v:
            self.conf["voix"] = not self.conf["voix"]
            if self.conf["voix"]:
                self.demarrer_micro()
            else:
                self.arreter_micro()
            self._afficher("Suivi vocal activé" if self.conf["voix"] else "Suivi vocal coupé", 2)
        elif k == Gdk.KEY_m:
            self.conf["miroir"] = not self.conf["miroir"]
        elif k in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add):
            self._taille_police(2)
        elif k in (Gdk.KEY_minus, Gdk.KEY_KP_Subtract):
            self._taille_police(-2)
        elif Gdk.KEY_1 <= k <= Gdk.KEY_9:
            self.aller_section(k - Gdk.KEY_1)
        elif k == Gdk.KEY_Escape:
            self.close()
        else:
            return False
        self._dernier = time.monotonic()
        self.queue_draw()
        return True

    def _taille_police(self, delta: int) -> None:
        self.conf["police"] = max(18, min(64, int(self.conf["police"]) + delta))
        self._reflow()

    def _preset(self, nom: str) -> None:
        self._preset_courant = nom
        zone = self._zone()
        rect = geometrie.preset(nom, zone, 0.5)
        self._appliquer(rect)
        config.memoriser_geometrie(self.conf, zone, self._rect)
        self._repere_fin = time.monotonic() + 2.0
        self._afficher(f"Taille {nom}", 1.2)
        if self.on_sauver:
            self.on_sauver()

    # ----------------------------------------------------------------- verrou
    def _appliquer_verrou(self) -> None:
        win = self.get_window()
        if win is None:
            return
        try:
            if not self._drapeau_verrou:
                if self._region_verrou is not None:
                    win.input_shape_combine_region(None)
                    self._region_verrou = None
                return
            rectangles = [(int(x), int(y), int(w), int(h))
                          for x, y, w, h, _action in self._zones_fixes]
            if rectangles == self._region_verrou:
                return
            region = cairo.Region([cairo.RectangleInt(*r) for r in rectangles])
            win.input_shape_combine_region(region)
            self._region_verrou = rectangles
        except (TypeError, GLib.Error, AttributeError):
            pass

    def _on_destroy(self, *_a):
        if self._timer_id:
            GLib.source_remove(self._timer_id)
            self._timer_id = 0
        if self._reflow_id:
            GLib.source_remove(self._reflow_id)
            self._reflow_id = 0
        self.arreter_micro()
        self._sauver_position()
        if self.on_fermer:
            self.on_fermer(self)

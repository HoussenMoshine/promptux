"""Fenêtre principale : choix du script, édition, réglages."""
from __future__ import annotations

import time
from collections import namedtuple
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

import audio
import config
import script as script_mod
from bandeau import Bandeau

# Colonnes du modèle de l'explorateur.
COL_NOM, COL_ICONE, COL_DOSSIER, COL_CHEMIN = range(4)

# Table unique des raccourcis : elle alimente l'aide et les tests. `cles` sont
# les signatures réellement traitées (nom Gdk.keyval_name, Ctrl, Maj) ou les
# gestes souris ; elles doivent toutes figurer dans les tables de dispatch.
Raccourci = namedtuple("Raccourci", "touche portee description cles section")

RACCOURCIS = (
    Raccourci("Espace", "bandeau", "pause / reprendre",
              (("space", False, False),), "Raccourcis du bandeau"),
    Raccourci("↑ ↓", "bandeau", "défiler le texte (Maj : vitesse ±)",
              (("Up", False, False), ("Down", False, False)), "Raccourcis du bandeau"),
    Raccourci("[ ]", "bandeau", "vitesse − / +",
              (("bracketleft", False, False), ("bracketright", False, False)),
              "Raccourcis du bandeau"),
    Raccourci("Page↑ Page↓", "bandeau", "section précédente / suivante",
              (("Page_Up", False, False), ("Page_Down", False, False)),
              "Raccourcis du bandeau"),
    Raccourci("1 … 9", "bandeau", "aller à la section",
              tuple((str(i), False, False) for i in range(1, 10)), "Raccourcis du bandeau"),
    Raccourci("Début / Fin", "bandeau", "début / fin du script",
              (("Home", False, False), ("End", False, False)), "Raccourcis du bandeau"),
    Raccourci("H", "bandeau", "masquer / rétablir tous les overlays",
              (("h", False, False), ("H", False, False)), "Raccourcis du bandeau"),
    Raccourci("V", "bandeau", "suivi vocal on/off",
              (("v", False, False),), "Raccourcis du bandeau"),
    Raccourci("M", "bandeau", "miroir",
              (("m", False, False),), "Raccourcis du bandeau"),
    Raccourci("+ −", "bandeau", "taille de police",
              (("plus", False, False), ("equal", False, False), ("KP_Add", False, False),
               ("minus", False, False), ("KP_Subtract", False, False)),
              "Raccourcis du bandeau"),
    Raccourci("Ctrl ↑ ↓", "bandeau", "hauteur du bandeau",
              (("Up", True, False), ("Down", True, False)), "Raccourcis du bandeau"),
    Raccourci("Ctrl ← →", "bandeau", "largeur du bandeau",
              (("Left", True, False), ("Right", True, False)), "Raccourcis du bandeau"),
    Raccourci("Ctrl 1 2 3", "bandeau", "tailles S / M / L",
              (("1", True, False), ("2", True, False), ("3", True, False)),
              "Raccourcis du bandeau"),
    Raccourci("Ctrl L", "bandeau", "verrouiller (témoin persistant, clics traversants)",
              (("l", True, False), ("L", True, False)), "Raccourcis du bandeau"),
    Raccourci("Ctrl E", "bandeau", "revenir à l'éditeur",
              (("e", True, False), ("E", True, False)), "Raccourcis du bandeau"),
    Raccourci("Ctrl Q", "bandeau", "fermer le bandeau",
              (("q", True, False), ("Q", True, False)), "Raccourcis du bandeau"),
    Raccourci("Échap", "bandeau", "fermer le bandeau",
              (("Escape", False, False),), "Raccourcis du bandeau"),

    Raccourci("clic ✕ / éditeur", "bandeau", "fermer / revenir à l'éditeur (même verrouillé)",
              ("clic",), "Bandeau — souris"),
    Raccourci("glisser le texte", "bandeau", "défiler ; la lecture se met en pause",
              ("glisser",), "Bandeau — souris"),
    Raccourci("molette", "bandeau", "défiler (Maj : pas fin)",
              ("molette", "Maj+molette"), "Bandeau — souris"),
    Raccourci("barre à droite", "bandeau", "attraper la poignée pour sauter",
              ("barre",), "Bandeau — souris"),
    Raccourci("bords et coins", "bandeau", "redimensionner",
              ("bords",), "Bandeau — souris"),
    Raccourci("Alt + glisser", "bandeau", "déplacer (ou bouton 2 / bord haut)",
              ("deplacer",), "Bandeau — souris"),
    Raccourci("Ctrl + molette", "bandeau", "redimensionner (Maj : hauteur)",
              ("Ctrl+molette", "Ctrl+Maj+molette"), "Bandeau — souris"),

    Raccourci("clic", "éditeur", "ouvrir un script", ("clic",), "Explorateur"),
    Raccourci("double-clic", "éditeur", "ouvrir un dossier / le replier",
              ("double-clic",), "Explorateur"),
    Raccourci("clic droit", "éditeur", "nouveau, renommer, dupliquer, masquer, supprimer",
              ("clic droit",), "Explorateur"),
    Raccourci("F2", "éditeur", "renommer la sélection",
              (("F2", False, False),), "Explorateur"),
    Raccourci("Suppr", "éditeur", "supprimer la sélection (confirmation)",
              (("Delete", False, False),), "Explorateur"),
    Raccourci("Ctrl D", "éditeur", "dupliquer le script sélectionné",
              (("d", True, False),), "Explorateur"),
    Raccourci("Ctrl Maj N", "éditeur", "nouveau dossier à la racine",
              (("n", True, True),), "Explorateur"),

    Raccourci("Ctrl N", "éditeur", "nouveau script",
              (("n", True, False),), "Éditeur"),
    Raccourci("Ctrl O", "éditeur", "ouvrir un script",
              (("o", True, False),), "Éditeur"),
    Raccourci("Ctrl S", "éditeur", "enregistrer",
              (("s", True, False),), "Éditeur"),
    Raccourci("Ctrl F", "éditeur", "rechercher dans le script",
              (("f", True, False),), "Éditeur"),
    Raccourci("Entrée / Maj+Entrée", "éditeur", "résultat suivant / précédent (bouclé)",
              (("Return", False, False), ("Return", False, True)), "Éditeur"),
    Raccourci("Échap", "éditeur", "fermer la recherche et revenir au texte",
              (("Escape", False, False),), "Éditeur"),
    Raccourci("Ctrl + molette", "éditeur", "taille de police (session seulement)",
              ("Ctrl+molette",), "Éditeur"),
    Raccourci("Ctrl P", "éditeur", "aller au bandeau (le lancer si besoin)",
              (("p", True, False),), "Éditeur"),
)

NOTES_AIDE = (
    "Le bandeau et l'éditeur sont deux fenêtres indépendantes :",
    "✕ ferme le bandeau, le bouton éditeur (ou Ctrl+E) revient à l'éditeur,",
    "le bouton « basculer » (ou Ctrl+P) va au bandeau et le lance au besoin.",
    "« Masquer » retire de l'affichage seulement ; « Supprimer » efface vraiment",
    "(dossier = récursif, confirmé). Rien ne sort du dossier des scripts.",
    "Un élément masqué disparaît pour de bon de l'arbre : « Éléments masqués »",
    "le réaffiche. L'arbre suit tout seul les changements du disque.",
    "OBS : capture un périphérique vidéo (webcam), pas l'écran.",
)


def generer_aide() -> str:
    """Construit l'aide depuis RACCOURCIS, sans liste de touches en doublon."""
    lignes = ["Aide — raccourcis"]
    section = None
    for raccourci in RACCOURCIS:
        if raccourci.section != section:
            section = raccourci.section
            lignes.extend(("", section))
        lignes.append(f"  {raccourci.touche:<20}{raccourci.description}")
    lignes.extend(("", *NOTES_AIDE))
    return "\n".join(lignes)


AIDE = generer_aide()

# Signatures (nom Gdk.keyval_name, Ctrl, Maj) → callback pour le dispatch
# clavier de l'éditeur. Échap est traité à part (condition sur la recherche),
# mais reste dans la table pour que l'aide et les tests le voient.
TOUCHES_EDITEUR = {
    ("n", True, False): "_nouveau",
    ("o", True, False): "_ouvrir",
    ("s", True, False): "_enregistrer",
    ("f", True, False): "_rechercher",
    ("p", True, False): "_basculer",
    ("d", True, False): "_action_dupliquer",
    ("n", True, True): "_nouveau_dossier",
    ("F2", False, False): "_action_renommer",
    ("Delete", False, False): "_action_supprimer",
    ("Escape", False, False): "_fermer_recherche",
}

# Gtk.SearchEntry émet next-match sur Entrée et previous-match sur Maj+Entrée.
TOUCHES_RECHERCHE = {
    ("Return", False, False): "_resultat_suivant",
    ("Return", False, True): "_resultat_precedent",
}

GESTES_EDITEUR = frozenset({"clic", "double-clic", "clic droit", "Ctrl+molette"})


# Table unique des boutons de l'éditeur : construction de l'interface,
# sensibilité et tests vérifient exactement les mêmes entrées.
# Bouton(zone, clé, icône, libellé court, infobulle, callback, précondition,
#        libellé permanent)
Bouton = namedtuple(
    "Bouton", "zone cle icone libelle infobulle callback precondition toujours_libelle")

ICONE_FALLBACK = "dialog-information"

# Icônes présentes dans Adwaita/Mint, vérifiées via Gtk.IconTheme.has_icon().
ICONES_AUTORISEES = frozenset({
    "document-new-symbolic", "document-open-symbolic", "document-save-symbolic",
    "media-playback-start-symbolic", "emblem-system-symbolic",
    "help-browser-symbolic", "view-restore-symbolic", "folder-new-symbolic",
    "document-edit-symbolic", "edit-copy-symbolic", "edit-delete-symbolic",
    "view-reveal-symbolic", "view-refresh-symbolic", ICONE_FALLBACK,
})

# Préconditions d'effet réel : None = toujours, sinon état de sélection/bandeau.
PRECONDITIONS = (None, "selection", "fichier")
ENTETE_A_DROITE = frozenset({"demarrer", "reglages", "aide", "basculer"})

BOUTONS = (
    Bouton("entete", "nouveau", "document-new-symbolic", "Nouveau",
           "Nouveau script (Ctrl+N)", "_nouveau", None, False),
    Bouton("entete", "ouvrir", "document-open-symbolic", "Ouvrir",
           "Ouvrir un script (Ctrl+O)", "_ouvrir", None, False),
    Bouton("entete", "enregistrer", "document-save-symbolic", "Enregistrer",
           "Enregistrer (Ctrl+S)", "_enregistrer", None, False),
    Bouton("entete", "demarrer", "media-playback-start-symbolic", "Démarrer",
           "Lancer le bandeau", "_demarrer", None, True),
    Bouton("entete", "reglages", "emblem-system-symbolic", "Réglages",
           "Réglages", "_reglages", None, False),
    Bouton("entete", "aide", "help-browser-symbolic", "Aide",
           "Aide et raccourcis", "_aide", None, False),
    Bouton("entete", "basculer", "view-restore-symbolic", "Bandeau",
           "Aller au bandeau (Ctrl+P) — le lance s'il n'est pas ouvert",
           "_basculer", None, False),

    Bouton("outils", "nouveau_outils", "document-new-symbolic", "Nouveau",
           "Nouveau script", "_nouveau", None, False),
    Bouton("outils", "dossier_nouveau", "folder-new-symbolic", "Dossier",
           "Nouveau dossier", "_nouveau_dossier", None, False),
    Bouton("outils", "renommer", "document-edit-symbolic", "Renommer",
           "Renommer le script ou le dossier sélectionné", "_action_renommer",
           "selection", False),
    Bouton("outils", "dupliquer", "edit-copy-symbolic", "Dupliquer",
           "Dupliquer le script sélectionné", "_action_dupliquer", "fichier", False),
    Bouton("outils", "supprimer", "edit-delete-symbolic", "Supprimer",
           "Supprimer définitivement la sélection", "_action_supprimer",
           "selection", False),
    Bouton("outils", "masques", "view-reveal-symbolic", "Éléments masqués",
           "Éléments masqués (affichage seulement)", "_action_gerer_masques",
           None, False),
    Bouton("outils", "actualiser", "view-refresh-symbolic", "Actualiser",
           "Actualiser l'explorateur", "_rafraichir", None, False),
)


# --------------------------------------------------------- logique explorateur
# Fonctions pures : cible, confirmation, restauration et touches sont calculées
# sans widget, donc testables sans affichage.

SELECTION_VIDE = ""          # demande explicite d'une sélection vide au rebuild


def cible_action(selection, dossier: Path) -> Path | None:
    """Cible d'une action, ou None si rien n'est sélectionné ou si elle sort du dossier."""
    if selection is None:
        return None
    try:
        chemin = Path(selection)
    except (TypeError, ValueError):
        return None
    return chemin if script_mod.sous(dossier, chemin) else None


def preparer_action(kind: str, selection, dossier: Path) -> dict | None:
    """Calcule la cible et, pour la suppression, la confirmation, sans widget.

    Toutes les actions qui touchent au disque passent par ici : l'interface ne
    fait qu'afficher le résultat et demander l'accord de l'utilisateur.
    """
    cible = cible_action(selection, dossier)
    if cible is None:
        return None
    confirmation = None
    if kind == "supprimer":
        est_dossier = cible.is_dir()
        nombre = script_mod.compter(cible) if est_dossier else 1
        confirmation = {
            "titre": f"Supprimer « {cible.name} » ?",
            "detail": (
                f"Ce dossier contient {nombre} script(s). "
                "Les sous-dossiers et tous les fichiers seront supprimés. "
                "Cette action est irréversible."
                if est_dossier else "Le script sera supprimé définitivement."),
            "bouton": "Supprimer",
        }
    return {"cible": cible, "confirmation": confirmation}


def selection_rafraichie(selection) -> str | None:
    """Sélection à conserver lors d'un actualisation, même si elle est vide.

    À la différence du chargement initial, Actualiser ne retombe pas sur le
    script ouvert : il garde la ligne choisie par l'utilisateur.
    """
    return str(selection) if selection is not None else SELECTION_VIDE


def selection_restaurable(selection, chemins) -> str | None:
    """La sélection demandée si sa ligne existe encore, sinon None."""
    if not selection:
        return None
    return selection if selection in chemins else None


def action_pour_touche(nom: str, controle: bool = False, maj: bool = False) -> str | None:
    """Nom du callback associé à une touche, sans dépendance à Gdk."""
    if not controle and maj:
        return None
    cle = (nom.lower() if controle else nom, controle, maj)
    if cle == ("Escape", False, False):
        return None  # Échap dépend de la recherche visible : traité à part.
    return TOUCHES_EDITEUR.get(cle)


# ------------------------------------------------ surveillance du dossier
# Gio signal un changement dans un dossier affiché. Les écritures de contenu
# (enregistrement d'un script) ne changent pas la liste : on ne reconstruit
# l'arbre que sur les événements qui peuvent créer, retirer ou renommer une
# ligne, sinon chaque auto-sauvegarde ferait sauter la liste.
EVENEMENTS_STRUCTURELS = frozenset({
    "created", "deleted", "moved", "renamed", "moved-in", "moved-out",
})


def evenement_structurel(nick: str | None) -> bool:
    """Vrai si cet événement de Gio.FileMonitor peut changer l'arborescence."""
    return (nick or "").lower() in EVENEMENTS_STRUCTURELS


# Taille de la fenêtre d'aide : jamais plus grande que l'écran, sinon la fin
# des raccourcis devient inatteignable sur un 1280 × 720.
AIDE_LARGEUR_MAX = 680
AIDE_HAUTEUR_MAX = 600


def taille_fenetre_aide(largeur_ecran: int, hauteur_ecran: int) -> tuple[int, int]:
    """Taille de l'aide qui tient dans l'écran, avec les marges des panneaux."""
    largeur = min(AIDE_LARGEUR_MAX, max(320, int(largeur_ecran * 0.85)))
    hauteur = min(AIDE_HAUTEUR_MAX, max(260, int(hauteur_ecran * 0.80)))
    return largeur, hauteur


def zone_utile(ecran) -> tuple[int, int]:
    """Largeur et hauteur utilisables de l'écran, sans les panneaux si possible."""
    try:
        moniteur = ecran.get_primary_monitor()
        travail = ecran.get_monitor_workarea(moniteur)
        return int(travail.width), int(travail.height)
    except (AttributeError, TypeError, GLib.Error):
        return int(ecran.get_width()), int(ecran.get_height())


# ------------------------------------------------ état / lecture (sans widget)
# conf["vitesse"] est une vitesse de défilement en px/s, pas une vitesse de
# lecture : la durée est estimée en mots par minute, réglable séparément.
CLES_VITESSE_LECTURE = ("mots_par_minute", "vitesse_lecture")
POLICE_EDITEUR_DEFAUT = 13       # px, repli si la config ne précise rien
POLICE_EDITEUR_MIN = 8
POLICE_EDITEUR_MAX = 32


def compter_mots(texte: str) -> int:
    """Nombre de mots, quels que soient les séparateurs (espaces, lignes)."""
    return len(texte.split())


def formater_duree(minutes: float) -> str:
    """Durée lisible : « 0 s », « 3 min », « 3 min 20 s »."""
    try:
        secondes = int(round(max(0.0, float(minutes)) * 60))
    except (TypeError, ValueError, OverflowError):
        secondes = 0
    if secondes < 60:
        return f"{secondes} s"
    entieres, restantes = divmod(secondes, 60)
    return f"{entieres} min {restantes} s" if restantes else f"{entieres} min"


def vitesse_lecture(conf: dict | None) -> int:
    """Mots par minute lus dans la config, avec repli sur la vitesse de référence."""
    for cle in CLES_VITESSE_LECTURE:
        try:
            valeur = int((conf or {}).get(cle, 0))
        except (TypeError, ValueError):
            continue
        if valeur > 0:
            return valeur
    return script_mod.MOTS_PAR_MINUTE


def duree_lecture(texte: str, conf: dict | None) -> float:
    """Durée estimée en minutes, à la vitesse de lecture configurée."""
    return compter_mots(texte) / vitesse_lecture(conf)


def etat_modifie(contenu: str, reference: str) -> bool:
    """Vrai si le tampon diffère de la dernière version connue du fichier."""
    return contenu != reference


def index_resultat(index: int, total: int, pas: int) -> int:
    """Index suivant ou précédent, bouclé aux extrémités ; -1 si total = 0."""
    if total <= 0:
        return -1
    if index < 0:
        return 0 if pas >= 0 else total - 1
    return (index + pas) % total


def taille_police_editeur(conf: dict | None) -> int:
    """Taille de la police de l'éditeur, bornée ; 13 px par défaut."""
    try:
        valeur = int((conf or {}).get("police_editeur", POLICE_EDITEUR_DEFAUT))
    except (TypeError, ValueError):
        return POLICE_EDITEUR_DEFAUT
    return max(POLICE_EDITEUR_MIN, min(POLICE_EDITEUR_MAX, valeur))


def _icone_disponible(nom: str) -> bool:
    """Vrai si le thème courant fournit l'icône ; sans écran, on fait confiance."""
    if not nom:
        return False
    try:
        theme = Gtk.IconTheme.get_default()
        return theme is not None and bool(theme.has_icon(nom))
    except Exception:
        return True


def _nouveau_bouton(spec, taille):
    """Bouton jamais vide : icône sûre, et libellé court si l'icône manque."""
    icone = spec.icone if _icone_disponible(spec.icone) else ICONE_FALLBACK
    bouton = Gtk.Button.new_from_icon_name(icone, taille)
    if spec.toujours_libelle or icone != spec.icone:
        bouton.set_label(spec.libelle)
    bouton.set_tooltip_text(spec.infobulle)
    return bouton


def _hexa(rgba) -> str:
    return "#%02X%02X%02X" % (int(rgba.red * 255), int(rgba.green * 255),
                              int(rgba.blue * 255))


class Editeur(Gtk.Window):
    def __init__(self, conf: dict):
        super().__init__(title="Promptux")
        self.conf = conf
        self.bandeau: Bandeau | None = None
        self.chemin: Path | None = None
        self.modifie = False
        self._reference = ""              # texte tel que lu/écrit sur le disque
        self._taille_police = taille_police_editeur(self.conf)
        self._chargement = False          # évite les boucles de sélection
        self._renommer_cible: Path | None = None
        self._maj_sections_en_cours = False
        self._index_sections: list[int] = []
        self._resultats: list[int] = []
        self._resultat_index = -1
        self._boutons: dict[str, Gtk.Button] = {}
        self._message_id = None
        self._moniteurs: dict[str, object] = {}   # un Gio.FileMonitor par dossier
        self._rafraichir_id = None                # reconstruction différée

        self.set_default_size(880, 620)
        self.set_position(Gtk.WindowPosition.CENTER)

        entete = Gtk.HeaderBar()
        entete.set_show_close_button(True)
        entete.set_title("Promptux")
        entete.set_subtitle("")
        self.set_titlebar(entete)
        self._entete = entete

        for spec in BOUTONS:
            if spec.zone != "entete":
                continue
            bouton = _nouveau_bouton(spec, Gtk.IconSize.BUTTON)
            bouton.connect("clicked", getattr(self, spec.callback))
            self._boutons[spec.cle] = bouton
            if spec.cle in ENTETE_A_DROITE:
                if spec.cle == "demarrer":
                    bouton.get_style_context().add_class("suggested-action")
                entete.pack_end(bouton)
            else:
                entete.pack_start(bouton)
        self.btn_demarrer = self._boutons["demarrer"]
        self.btn_basculer = self._boutons["basculer"]

        # --- corps ---
        boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(boite)

        panneau = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        panneau.set_position(int(self.conf.get("panneau_position", 260)))
        panneau.connect("notify::position", self._panneau_change)
        boite.pack_start(panneau, True, True, 0)

        gauche = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.dossier = Path(conf.get("dossier_scripts") or config.script_dir())

        entete_liste = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        entete_liste.set_margin_start(8)
        entete_liste.set_margin_end(8)
        entete_liste.set_margin_top(6)
        entete_liste.set_margin_bottom(2)
        titre_liste = Gtk.Label(label="Scripts", xalign=0)
        self.titre_liste = titre_liste
        titre_liste.get_style_context().add_class("dim-label")
        entete_liste.pack_start(titre_liste, True, True, 0)

        self.dossier_btn = Gtk.FileChooserButton(title="Dossier des scripts")
        self.dossier_btn.set_action(Gtk.FileChooserAction.SELECT_FOLDER)
        self.dossier_btn.set_tooltip_text("Choisir le dossier des scripts")
        try:
            self.dossier_btn.set_current_folder(str(self.dossier))
        except (GLib.Error, OSError):
            pass
        self.dossier_btn.connect("file-set", self._dossier_change)
        entete_liste.pack_end(self.dossier_btn, False, False, 0)
        gauche.pack_start(entete_liste, False, False, 0)

        outils = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        outils.set_margin_start(6)
        outils.set_margin_end(6)
        outils.set_margin_bottom(4)

        for spec in BOUTONS:
            if spec.zone != "outils":
                continue
            bouton = _nouveau_bouton(spec, Gtk.IconSize.MENU)
            bouton.connect("clicked", getattr(self, spec.callback))
            bouton.set_relief(Gtk.ReliefStyle.NONE)
            outils.pack_start(bouton, False, False, 0)
            self._boutons[spec.cle] = bouton
            if spec.cle == "masques":
                self.btn_masques = bouton
                outils.pack_start(Gtk.Label(), True, True, 0)
        gauche.pack_start(outils, False, False, 0)

        defil_liste = Gtk.ScrolledWindow()
        defil_liste.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        gauche.pack_start(defil_liste, True, True, 0)

        self.arbre = Gtk.TreeStore(str, str, bool, object)
        self.explorateur = Gtk.TreeView(model=self.arbre)
        self.explorateur.set_headers_visible(False)
        self.explorateur.set_search_column(COL_NOM)
        self.selection = self.explorateur.get_selection()
        self.selection.set_mode(Gtk.SelectionMode.SINGLE)
        self.selection.connect("changed", self._selection_arbre)
        self.explorateur.connect("row-activated", self._ligne_activee)
        self.explorateur.connect("button-press-event", self._sur_explorateur)

        colonne = Gtk.TreeViewColumn("Script")
        rendu_icone = Gtk.CellRendererPixbuf()
        colonne.pack_start(rendu_icone, False)
        colonne.add_attribute(rendu_icone, "icon-name", COL_ICONE)
        self.cellule_nom = Gtk.CellRendererText()
        self.cellule_nom.set_property("ellipsize", Pango.EllipsizeMode.END)
        self.cellule_nom.connect("edited", self._nom_edite)
        colonne.pack_start(self.cellule_nom, True)
        colonne.add_attribute(self.cellule_nom, "text", COL_NOM)
        self.colonne_nom = colonne
        self.explorateur.append_column(colonne)
        defil_liste.add(self.explorateur)
        panneau.pack1(gauche, False, False)

        defil_texte = Gtk.ScrolledWindow()
        defil_texte.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self.texte = Gtk.TextView()
        self.texte.set_wrap_mode(Gtk.WrapMode.WORD)
        self.texte.set_left_margin(24)
        self.texte.set_right_margin(24)
        self.texte.set_top_margin(18)
        self.texte.set_bottom_margin(18)
        self._appliquer_police()
        buf = self.texte.get_buffer()
        buf.connect("changed", self._texte_change)
        buf.connect("notify::cursor-position", self._curseur_change)
        self.texte.connect("scroll-event", self._molette_texte)
        defil_texte.add(self.texte)
        panneau.pack2(defil_texte, True, True)

        barre = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        barre.set_margin_start(10)
        barre.set_margin_end(10)
        barre.set_margin_top(4)
        barre.set_margin_bottom(6)
        boite.pack_start(barre, False, False, 0)
        self.etat = Gtk.Label(label="")
        self.etat.set_xalign(0)
        self.etat.get_style_context().add_class("dim-label")
        barre.pack_start(self.etat, True, True, 0)

        self.info_micro = Gtk.Label(label="")
        self.info_micro.get_style_context().add_class("dim-label")
        barre.pack_end(self.info_micro, False, False, 0)

        self.sections_combo = Gtk.ComboBoxText()
        self.sections_combo.set_tooltip_text("Aller à une section")
        self.sections_combo.set_size_request(170, -1)
        self.sections_combo.connect("changed", self._section_texte)
        barre.pack_end(self.sections_combo, False, False, 0)

        self.compteur_recherche = Gtk.Label(label="0/0")
        self.compteur_recherche.set_tooltip_text("Résultat courant / total")
        self.compteur_recherche.set_width_chars(7)
        self.compteur_recherche.get_style_context().add_class("dim-label")
        barre.pack_end(self.compteur_recherche, False, False, 0)

        self.recherche = Gtk.SearchEntry()
        self.recherche.set_placeholder_text("Rechercher (Ctrl+F)")
        self.recherche.set_width_chars(22)
        self.recherche.connect("search-changed", self._recherche)
        self.recherche.connect("next-match", lambda *_a: self._resultat_recherche(False))
        self.recherche.connect("previous-match", lambda *_a: self._resultat_recherche(True))
        barre.pack_end(self.recherche, False, False, 0)

        # Barre d'état permanente, en bas de fenêtre : ce que Promptux
        # surveille pendant l'écriture, sans dialogue ni clic.
        statut = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        statut.set_margin_start(10)
        statut.set_margin_end(10)
        statut.set_margin_bottom(5)
        boite.pack_start(statut, False, False, 0)
        self.statut_mots = Gtk.Label(label="")
        self.statut_duree = Gtk.Label(label="")
        self.statut_ligne = Gtk.Label(label="")
        for label in (self.statut_mots, self.statut_duree, self.statut_ligne):
            label.get_style_context().add_class("dim-label")
        self.statut_ligne.set_xalign(1)
        statut.pack_start(self.statut_mots, False, False, 0)
        statut.pack_start(self.statut_duree, False, False, 0)
        statut.pack_end(self.statut_ligne, True, True, 0)

        self.connect("delete-event", self._fermer)
        self.connect("key-press-event", self._on_touche)
        self._sauvegarde_id = GLib.timeout_add(5000, self._auto_sauvegarde)
        self._maj_arbre()
        self._charger_dernier()
        self._maj_etat()
        self._maj_statut()
        self._maj_compteur_recherche()
        self._maj_sensibilite()

    # ------------------------------------------------------------- fichiers
    # ------------------------------------------------------------ explorateur
    def _collecter_chemins(self, iter_, sortie: set[str]) -> None:
        while iter_ is not None:
            valeur = self.arbre[iter_][COL_CHEMIN]
            if valeur is not None:
                sortie.add(str(valeur))
            enfant = self.arbre.iter_children(iter_)
            if enfant is not None:
                self._collecter_chemins(enfant, sortie)
            iter_ = self.arbre.iter_next(iter_)

    def _maj_arbre(self, selection: str | None = None) -> None:
        """Reconstruit l'arbre en conservant dossiers ouverts et sélection."""
        expandes: set[str] = set()
        self._collecter_expandes(self.arbre.get_iter_first(), expandes)
        if selection is None and self.chemin is not None:
            selection = str(self.chemin)
        ancien = self._chargement
        self._chargement = True
        try:
            self._nettoyer_masques()
            self.arbre.clear()
            self._remplir(None, self.dossier, self._masques_actifs())
            if self.arbre.iter_n_children(None) == 0:
                self.arbre.append(None, [
                    "Aucun script visible — voir « Éléments masqués »",
                    "dialog-information", False, None])
            self._retablir_expandes(self.arbre.get_iter_first(), expandes)
            chemins: set[str] = set()
            self._collecter_chemins(self.arbre.get_iter_first(), chemins)
            cible = selection_restaurable(selection, chemins)
            if cible is None:
                self.selection.unselect_all()
            else:
                trouve = self._trouver_iter(Path(cible))
                if trouve is not None:
                    parent = self.arbre.iter_parent(trouve)
                    while parent is not None:
                        self.explorateur.expand_row(self.arbre.get_path(parent), False)
                        parent = self.arbre.iter_parent(parent)
                    self.selection.select_iter(trouve)
                    try:
                        self.explorateur.scroll_to_cell(
                            self.arbre.get_path(trouve), None, False, 0.0, 0.0)
                    except (TypeError, GLib.Error):
                        pass
        finally:
            self._chargement = ancien
        self._maj_badge_masques()
        self._surveiller()

    def _masques_actifs(self) -> list[str]:
        """Tous les masques appliqués : un élément masqué disparaît vraiment.

        Aucune exception pour le script ouvert : sinon un dossier masqué
        resterait affiché dès qu'il contient la ligne en cours de lecture.
        """
        return (script_mod.masques_valides(self.conf.get("dossiers_masques", ()), self.dossier)
                + script_mod.masques_valides(self.conf.get("fichiers_masques", ()), self.dossier))

    def _nettoyer_masques(self) -> None:
        """Oublie les masques dont la cible n'existe plus sur le disque."""
        if not self.dossier.is_dir():
            return                      # dossier indisponible : on ne perd rien
        change = False
        for cle in ("dossiers_masques", "fichiers_masques"):
            avant = list(self.conf.get(cle, []) or [])
            apres = script_mod.masques_valides(avant, self.dossier)
            if apres != avant:
                self.conf[cle] = apres
                change = True
        if change:
            self._sauver_conf()
            self._maj_badge_masques()

    # ---------------------------------------------------- suivi du disque
    def _dossiers_affiches(self) -> list[Path]:
        """Dossier racine et tous les dossiers présents dans l'arbre."""
        sortie = [self.dossier]

        def parcourir(iter_) -> None:
            while iter_ is not None:
                ligne = self.arbre[iter_]
                if ligne[COL_DOSSIER] and ligne[COL_CHEMIN] is not None:
                    sortie.append(ligne[COL_CHEMIN])
                parcourir(self.arbre.iter_children(iter_))
                iter_ = self.arbre.iter_next(iter_)

        parcourir(self.arbre.get_iter_first())
        return sortie

    def _surveiller(self) -> None:
        """Pose un moniteur sur chaque dossier affiché, pour suivre le disque."""
        voulus = [str(chemin) for chemin in self._dossiers_affiches()]
        if set(voulus) == set(self._moniteurs):
            return
        for moniteur in self._moniteurs.values():
            moniteur.cancel()
        self._moniteurs = {}
        for chemin in voulus:
            try:
                moniteur = Gio.File.new_for_path(chemin).monitor_directory(
                    Gio.FileMonitorFlags.WATCH_MOVES, None)
            except (GLib.Error, OSError):
                continue
            moniteur.connect("changed", self._sur_changement)
            self._moniteurs[chemin] = moniteur

    def _sur_changement(self, _moniteur, _fichier, _autre, evenement) -> None:
        """Un changement structurel a eu lieu : une seule reconstruction, différée."""
        if not evenement_structurel(evenement.value_nick):
            return
        if self._rafraichir_id is None:
            self._rafraichir_id = GLib.timeout_add(400, self._rafraichir_auto)

    def _rafraichir_auto(self) -> bool:
        self._rafraichir_id = None
        if self.cellule_nom.get_property("editable"):
            return False              # renommage en cours : la saisie reste intacte
        self._nettoyer_masques()
        if self._chemins_disque() == self._chemins_arbre():
            return False              # rien de visible n'a changé : on ne touche à rien
        self._maj_arbre(selection_rafraichie(self._selection_path()))
        self._maj_sensibilite()
        return False

    def _chemins_arbre(self) -> frozenset[str]:
        """Chemins actuellement affichés dans l'arbre."""
        chemins: set[str] = set()
        self._collecter_chemins(self.arbre.get_iter_first(), chemins)
        return frozenset(chemins)

    def _chemins_disque(self) -> frozenset[str]:
        """Chemins que l'arbre devrait afficher, d'après le disque."""
        sortie: set[str] = set()
        self._parcourir_disque(self.dossier, self._masques_actifs(), sortie)
        return frozenset(sortie)

    def _parcourir_disque(self, dossier: Path, masques, sortie: set[str]) -> None:
        dossiers, fichiers = script_mod.lister_enfants(dossier, masques)
        for chemin in dossiers:
            sortie.add(str(chemin))
            self._parcourir_disque(chemin, masques, sortie)
        for chemin in fichiers:
            sortie.add(str(chemin))

    def _maj_badge_masques(self) -> None:
        if not hasattr(self, "btn_masques"):
            return
        nombre = len(self._masques_actifs())
        self.btn_masques.set_tooltip_text(
            f"Éléments masqués ({nombre}) — affichage seulement")
        self.titre_liste.set_text(
            f"Scripts · {nombre} masqué(s)" if nombre else "Scripts")

    def _trouver_iter(self, chemin: Path, iter_=None):
        if iter_ is None:
            iter_ = self.arbre.get_iter_first()
        while iter_ is not None:
            if self.arbre[iter_][COL_CHEMIN] == chemin:
                return iter_
            enfant = self.arbre.iter_children(iter_)
            if enfant is not None:
                trouve = self._trouver_iter(chemin, enfant)
                if trouve is not None:
                    return trouve
            iter_ = self.arbre.iter_next(iter_)
        return None

    def _collecter_expandes(self, iter_, sortie: set[str]) -> None:
        while iter_ is not None:
            ligne = self.arbre[iter_]
            if ligne[COL_DOSSIER] and self.explorateur.row_expanded(self.arbre.get_path(iter_)):
                sortie.add(str(ligne[COL_CHEMIN]))
            enfant = self.arbre.iter_children(iter_)
            if enfant is not None:
                self._collecter_expandes(enfant, sortie)
            iter_ = self.arbre.iter_next(iter_)

    def _remplir(self, parent, dossier: Path, masques) -> None:
        dossiers, fichiers = script_mod.lister_enfants(dossier, masques)
        for chemin in dossiers:
            iter_ = self.arbre.append(parent, [chemin.name, "folder", True, chemin])
            self._remplir(iter_, chemin, masques)
        for chemin in fichiers:
            self.arbre.append(parent, [chemin.name, "text-x-generic", False, chemin])

    def _retablir_expandes(self, iter_, expandes: set[str]) -> None:
        while iter_ is not None:
            ligne = self.arbre[iter_]
            if (ligne[COL_DOSSIER] and str(ligne[COL_CHEMIN]) in expandes):
                self.explorateur.expand_row(self.arbre.get_path(iter_), False)
            enfant = self.arbre.iter_children(iter_)
            if enfant is not None:
                self._retablir_expandes(enfant, expandes)
            iter_ = self.arbre.iter_next(iter_)

    def _parcours_selection(self, iter_) -> bool:
        while iter_ is not None:
            if self.arbre[iter_][COL_CHEMIN] == self.chemin:
                self.selection.select_iter(iter_)
                return True
            enfant = self.arbre.iter_children(iter_)
            if enfant is not None and self._parcours_selection(enfant):
                return True
            iter_ = self.arbre.iter_next(iter_)
        return False

    def _selectionner_arbre(self) -> None:
        ancien = self._chargement
        self._chargement = True
        try:
            if self.chemin is None or not self._parcours_selection(self.arbre.get_iter_first()):
                self.selection.unselect_all()
        finally:
            self._chargement = ancien

    def _selection_path(self) -> Path | None:
        modele, iter_ = self.selection.get_selected()
        return modele[iter_][COL_CHEMIN] if iter_ is not None else None

    def _selection_cible(self) -> Path | None:
        """Sélection utilisable, c'est-à-dire dans le dossier des scripts."""
        return cible_action(self._selection_path(), self.dossier)

    def _est_actif(self, precondition) -> bool:
        """Vrai si la précondition d'effet du bouton est remplie."""
        if precondition is None:
            return True
        cible = self._selection_cible()
        if cible is None:
            return False
        if precondition == "fichier":
            return not cible.is_dir()
        return True

    def _maj_sensibilite(self) -> None:
        """Grise les boutons dont l'action n'aurait aucun effet."""
        if not hasattr(self, "selection"):
            return
        for spec in BOUTONS:
            if spec.precondition is None:
                continue
            bouton = self._boutons.get(spec.cle)
            if bouton is not None:
                bouton.set_sensitive(self._est_actif(spec.precondition))

    def _selection_arbre(self, selection) -> None:
        self._maj_sensibilite()
        if self._chargement:
            return
        modele, iter_ = selection.get_selected()
        if iter_ is None or modele[iter_][COL_DOSSIER]:
            return
        chemin = modele[iter_][COL_CHEMIN]
        if chemin is None or chemin == self.chemin:
            return
        self._charger(chemin)

    def _ligne_activee(self, _vue, chemin, _colonne) -> None:
        iter_ = self.arbre.get_iter(chemin)
        if iter_ is None or self.arbre[iter_][COL_CHEMIN] is None:
            return
        if self.arbre[iter_][COL_DOSSIER]:
            if self.explorateur.row_expanded(chemin):
                self.explorateur.collapse_row(chemin)
            else:
                self.explorateur.expand_row(chemin, False)
        else:
            self._charger(self.arbre[iter_][COL_CHEMIN])

    def _ajouter_menu(self, menu, libelle: str, fonction, donnee=None) -> None:
        item = Gtk.MenuItem(label=libelle)
        item.connect("activate", lambda _i, f=fonction, d=donnee: f(d))
        menu.append(item)

    def _sur_explorateur(self, vue, event):
        if event.type != Gdk.EventType.BUTTON_PRESS or event.button != 3:
            return False
        info = vue.get_path_at_pos(int(event.x), int(event.y))
        if info:
            self.selection.select_path(info[0])
        else:
            # Clic droit dans le vide : aucune cible, surtout pas l'ancienne
            # sélection, qui ne doit pas être renommée ni supprimée.
            self.selection.unselect_all()
        menu = Gtk.Menu()
        cible = cible_action(self._selection_path(), self.dossier)
        if cible is not None:
            if cible.is_dir():
                self._ajouter_menu(menu, "Nouveau script ici", self._action_nouveau_script, cible)
                self._ajouter_menu(menu, "Nouveau dossier ici", self._action_nouveau_dossier, cible)
                menu.append(Gtk.SeparatorMenuItem())
                self._ajouter_menu(menu, "Renommer le dossier…", self._action_renommer, cible)
                self._ajouter_menu(menu, "Masquer ce dossier (affichage seulement)",
                                   self._action_masquer, cible)
                self._ajouter_menu(menu, "Supprimer définitivement le dossier",
                                   self._action_supprimer, cible)
            else:
                self._ajouter_menu(menu, "Ouvrir", self._action_ouvrir_script, cible)
                self._ajouter_menu(menu, "Renommer…", self._action_renommer, cible)
                self._ajouter_menu(menu, "Dupliquer", self._action_dupliquer, cible)
                self._ajouter_menu(menu, "Masquer ce script (affichage seulement)",
                                   self._action_masquer, cible)
                menu.append(Gtk.SeparatorMenuItem())
                self._ajouter_menu(menu, "Supprimer définitivement le script",
                                   self._action_supprimer, cible)
            self._ajouter_menu(menu, "Ouvrir dans le gestionnaire",
                               self._action_gestionnaire, cible)
            menu.append(Gtk.SeparatorMenuItem())
        self._ajouter_menu(menu, "Nouveau script", self._action_nouveau_script, self.dossier)
        self._ajouter_menu(menu, "Nouveau dossier", self._action_nouveau_dossier, self.dossier)
        self._ajouter_menu(menu, "Éléments masqués…", self._action_gerer_masques)
        self._ajouter_menu(menu, "Actualiser", self._rafraichir)
        menu.show_all()
        menu.popup(None, None, None, None, event.button, event.time)
        return True

    def _demander_texte(self, titre: str, libelle: str, valeur: str = "") -> str | None:
        dialogue = Gtk.Dialog(title=titre, transient_for=self, modal=True)
        dialogue.add_buttons("Annuler", Gtk.ResponseType.CANCEL,
                             "Valider", Gtk.ResponseType.OK)
        boite = dialogue.get_content_area()
        boite.set_spacing(8)
        boite.set_margin_start(16)
        boite.set_margin_end(16)
        boite.set_margin_top(12)
        boite.set_margin_bottom(12)
        boite.add(Gtk.Label(label=libelle, xalign=0))
        champ = Gtk.Entry()
        champ.set_text(valeur or "")
        champ.set_activates_default(True)
        boite.add(champ)
        dialogue.set_default_response(Gtk.ResponseType.OK)
        dialogue.show_all()
        reponse = dialogue.run()
        texte = champ.get_text().strip()
        dialogue.destroy()
        return texte if reponse == Gtk.ResponseType.OK else None

    def _panneau_change(self, panneau, _propriete) -> None:
        self.conf["panneau_position"] = panneau.get_position()

    # ------------------------------------------------------------- fichiers

    def _dossier_change(self, _bouton=None) -> None:
        chemin = self.dossier_btn.get_filename()
        if not chemin:
            return
        self.dossier = Path(chemin)
        self.conf["dossier_scripts"] = str(self.dossier)
        for cle in ("dossiers_masques", "fichiers_masques"):
            self.conf[cle] = script_mod.nettoyer_masques(self.conf.get(cle, []), self.dossier)
        self._sauver_conf()
        self._maj_arbre()

    def _rafraichir(self, _bouton=None) -> None:
        self._maj_arbre(selection_rafraichie(self._selection_path()))
        self._message("Explorateur actualisé.")
        self._maj_sensibilite()

    def _charger_dernier(self) -> None:
        dernier = self.conf.get("dernier_script", "")
        if dernier and Path(dernier).is_file():
            self._charger(Path(dernier))
            return
        scripts = script_mod.lister(self.dossier)
        if scripts:
            self._charger(scripts[0])
        else:
            self._charger(None)

    def _charger(self, chemin: Path | None) -> None:
        if self.modifie and chemin != self.chemin:
            if not self._proteger_modifications("Charger un autre script ?"):
                return
        self.chemin = chemin
        texte = ""
        if chemin is not None:
            try:
                texte = script_mod.lire(chemin)
            except OSError:
                texte = ""
            self.conf["dernier_script"] = str(chemin)
        else:
            self.conf["dernier_script"] = ""
        self._reference = texte
        self.texte.get_buffer().set_text(texte)
        self.modifie = etat_modifie(self._contenu(), self._reference)
        self.recherche.set_text("")
        self._recherche(self.recherche)
        self._maj_arbre()
        self._selectionner_arbre()
        self._maj_etat()
        self._maj_statut()

    def _contenu(self) -> str:
        buf = self.texte.get_buffer()
        return buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)

    def _nouveau(self, _bouton=None) -> None:
        self._action_nouveau_script(self.dossier)

    def _nouveau_dossier(self, _bouton=None) -> None:
        """Bouton « nouveau dossier » : toujours créé à la racine."""
        self._action_nouveau_dossier(self.dossier)

    def _action_ouvrir_script(self, chemin: Path | None) -> None:
        if chemin is not None:
            self._charger(chemin)

    def _action_nouveau_script(self, dossier: Path | None) -> None:
        if not self._proteger_modifications("Créer un nouveau script ?"):
            return
        dossier = dossier or self.dossier
        if not dossier.is_dir():
            self._message("Dossier des scripts introuvable : choisis un dossier avec le sélecteur.")
            return
        nom = self._demander_texte("Nouveau script", "Nom du script :", "mon-script")
        if nom is None:
            return
        chemin = script_mod.creer_script(dossier, nom)
        if chemin is None:
            self._alerte("Impossible de créer le script dans ce dossier.")
            return
        self._charger(chemin)

    def _action_nouveau_dossier(self, parent: Path | None) -> None:
        parent = parent or self.dossier
        nom = self._demander_texte("Nouveau dossier", "Nom du dossier :", "nouveau-dossier")
        if nom is None:
            return
        chemin = script_mod.creer_dossier(parent, nom)
        if chemin is None:
            self._alerte("Impossible de créer le dossier : nom déjà pris ou chemin invalide.")
            return
        self._maj_arbre(str(chemin))

    def _action_renommer(self, cible=None) -> None:
        preparation = preparer_action(
            "renommer", cible if isinstance(cible, Path) else self._selection_path(),
            self.dossier)
        if preparation is None:
            self._alerte("Sélectionne un script ou un dossier à renommer.")
            return
        cible = preparation["cible"]
        modele, iter_ = self.selection.get_selected()
        if iter_ is None:
            return
        self._renommer_cible = cible
        self.cellule_nom.set_property("editable", True)
        self.selection.unselect_all()
        self.selection.select_iter(iter_)
        ancien = self._chargement
        self._chargement = True
        try:
            self.explorateur.set_cursor_on_cell(
                self.arbre.get_path(iter_), self.colonne_nom, self.cellule_nom, True)
        finally:
            self._chargement = ancien

    def _nom_edite(self, _rendu, chemin, nouveau: str) -> None:
        self.cellule_nom.set_property("editable", False)
        iter_ = self.arbre.get_iter(chemin)
        if iter_ is None:
            return
        cible = self._renommer_cible or self.arbre[iter_][COL_CHEMIN]
        self._renommer_cible = None
        resultat = script_mod.renommer(cible, nouveau)
        if resultat is None:
            self._alerte("Renommage impossible : nom déjà utilisé ou invalide.")
            self._maj_arbre()
            return
        if self.chemin == cible:
            self.chemin = resultat
            self.conf["dernier_script"] = str(resultat)
            positions = self.conf.get("positions", {})
            if str(cible) in positions:
                positions[str(resultat)] = positions.pop(str(cible))
        ancien = str(cible.resolve())
        nouveau = str(resultat.resolve())
        for cle in ("dossiers_masques", "fichiers_masques"):
            masques = self.conf.get(cle, [])
            if ancien in masques:
                masques[masques.index(ancien)] = nouveau
                self._sauver_conf()
        self._maj_arbre(str(resultat))
        self._maj_etat()

    def _confirmer_suppression(self, confirmation: dict) -> bool:
        dialogue = Gtk.MessageDialog(
            transient_for=self, modal=True, message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.NONE, text=confirmation["titre"])
        dialogue.format_secondary_text(confirmation["detail"])
        dialogue.add_button("Annuler", Gtk.ResponseType.CANCEL)
        dialogue.add_button(confirmation["bouton"], Gtk.ResponseType.OK)
        dialogue.set_default_response(Gtk.ResponseType.CANCEL)
        ok = dialogue.run() == Gtk.ResponseType.OK
        dialogue.destroy()
        return ok

    def _confirmer_modifications(self, titre: str) -> str | None:
        """Demande Enregistrer / Abandonner / Annuler ; None si on annule."""
        dialogue = Gtk.MessageDialog(
            transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.NONE, text=titre)
        dialogue.format_secondary_text(
            "Ce script contient des modifications non enregistrées.")
        dialogue.add_button("Annuler", Gtk.ResponseType.CANCEL)
        dialogue.add_button("Abandonner", Gtk.ResponseType.DISCARD)
        dialogue.add_button("Enregistrer", Gtk.ResponseType.OK)
        dialogue.set_default_response(Gtk.ResponseType.OK)
        reponse = dialogue.run()
        dialogue.destroy()
        return {Gtk.ResponseType.OK: "enregistrer",
                Gtk.ResponseType.DISCARD: "abandonner"}.get(reponse)

    def _proteger_modifications(self, titre: str) -> bool:
        """Vrai si l'action peut continuer sans perdre le texte en cours."""
        if not self.modifie:
            return True
        choix = self._confirmer_modifications(titre)
        if choix == "enregistrer":
            return self._enregistrer()
        if choix == "abandonner":
            self._abandonner_modifications()
            return True
        return False

    def _abandonner_modifications(self) -> None:
        """Revient au texte du disque : l'action suivante remplacera le tampon."""
        self._reference = self._reference if self.chemin is not None else ""
        self.texte.get_buffer().set_text(self._reference)
        self.modifie = False
        self._maj_etat()
        self._maj_statut()

    def _action_supprimer(self, _cible=None) -> None:
        preparation = preparer_action(
            "supprimer", _cible if isinstance(_cible, Path) else self._selection_path(),
            self.dossier)
        if preparation is None:
            self._alerte("Rien à supprimer ici.\n"
                         "Seuls les éléments à l'intérieur du dossier des scripts "
                         "peuvent être supprimés.")
            return
        cible = preparation["cible"]
        if not self._confirmer_suppression(preparation["confirmation"]):
            return
        if not script_mod.supprimer(cible):
            self._alerte("Suppression impossible : vérifie les permissions du dossier.")
            return
        if self.chemin is not None and (self.chemin == cible or cible in self.chemin.parents):
            self.chemin = None
            self._reference = ""
            self.texte.get_buffer().set_text("")
            self.modifie = False
            self.conf["dernier_script"] = ""
        positions = self.conf.get("positions", {})
        for cle in list(positions):
            if cle == str(cible) or script_mod.sous(cible, Path(cle)):
                positions.pop(cle, None)
        for cle in ("dossiers_masques", "fichiers_masques"):
            masques = self.conf.get(cle, [])
            for masque in list(masques):
                if masque == str(cible.resolve()) or script_mod.sous(cible, Path(masque)):
                    masques.remove(masque)
        self._sauver_conf()
        self._maj_arbre()
        self._maj_etat()

    def _action_dupliquer(self, _cible=None) -> None:
        preparation = preparer_action(
            "dupliquer", _cible if isinstance(_cible, Path) else self._selection_path(),
            self.dossier)
        if preparation is None:
            self._alerte("Sélectionne un script à dupliquer.")
            return
        copie = script_mod.dupliquer(preparation["cible"])
        if copie is None:
            self._alerte("Duplication impossible.")
            return
        self._charger(copie)

    def _action_gestionnaire(self, cible: Path | None) -> None:
        if cible is None:
            return
        cible = cible if cible.is_dir() else cible.parent
        try:
            Gtk.show_uri_on_window(self, cible.as_uri(), Gdk.CURRENT_TIME)
        except (GLib.Error, OSError, AttributeError):
            self._alerte("Impossible d'ouvrir le gestionnaire de fichiers.")

    def _action_masquer(self, cible: Path | None = None) -> None:
        """Cache un dossier ou un script de l'explorateur, sans toucher au disque."""
        preparation = preparer_action("masquer", cible, self.dossier)
        if preparation is None:
            self._alerte("Sélectionne un dossier ou un script à masquer.")
            return
        cible = preparation["cible"]
        cle = "dossiers_masques" if cible.is_dir() else "fichiers_masques"
        masques = self.conf.setdefault(cle, [])
        chemin = str(cible.resolve())
        if chemin not in masques:
            masques.append(chemin)
        self._sauver_conf()
        self._maj_arbre()
        self._message(f"« {cible.name} » masqué — « Éléments masqués » le réaffiche.")

    def _action_gerer_masques(self, _bouton=None) -> None:
        dialogue = DossiersMasques(self, self.conf, self.dossier, self._rafraichir)
        dialogue.run()
        dialogue.destroy()

    def _ouvrir(self, _bouton=None) -> None:
        dialogue = Gtk.FileChooserDialog(
            title="Ouvrir un script", transient_for=self, action=Gtk.FileChooserAction.OPEN)
        dialogue.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Ouvrir", Gtk.ResponseType.OK)
        filtre = Gtk.FileFilter()
        filtre.set_name("Scripts Markdown")
        filtre.add_pattern("*.md")
        filtre.add_pattern("*.txt")
        dialogue.add_filter(filtre)
        try:
            dialogue.set_current_folder(str(self.dossier))
        except GLib.Error:
            pass
        if dialogue.run() == Gtk.ResponseType.OK:
            chemin = Path(dialogue.get_filename())
            dialogue.destroy()
            self._charger(chemin)
        else:
            dialogue.destroy()

    def _enregistrer(self, _bouton=None) -> bool:
        """Enregistre. Le paramètre est optionnel : Gtk envoie le bouton,
        mais les appels internes se font sans argument."""
        if self.chemin is None:
            return self._enregistrer_sous()
        if script_mod.ecrire(self.chemin, self._contenu()):
            self._reference = self._contenu()
            self.modifie = False
            self._maj_etat()
            self._maj_titre()
            return True
        self._message("Enregistrement impossible : vérifie les permissions du dossier.")
        return False

    def _enregistrer_sous(self) -> bool:
        dialogue = Gtk.FileChooserDialog(
            title="Enregistrer le script", transient_for=self, action=Gtk.FileChooserAction.SAVE)
        dialogue.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Enregistrer", Gtk.ResponseType.OK)
        dialogue.set_do_overwrite_confirmation(True)
        dialogue.set_current_name("mon-script.md")
        try:
            dialogue.set_current_folder(str(self.dossier))
        except GLib.Error:
            pass
        if dialogue.run() != Gtk.ResponseType.OK:
            dialogue.destroy()
            return False
        chemin = Path(dialogue.get_filename())
        dialogue.destroy()
        if chemin.suffix.lower() not in (".md", ".txt"):
            chemin = chemin.with_suffix(".md")
        self.chemin = chemin
        self.conf["dernier_script"] = str(chemin)
        self._maj_arbre()
        return self._enregistrer()

    def _auto_sauvegarde(self):
        if self.modifie and self.chemin is not None:
            self._enregistrer()
        return True

    # --------------------------------------------------------------- lecture
    def _demarrer(self, _bouton=None) -> None:
        if self.bandeau is not None:
            self.bandeau.present()
            return
        if self.chemin is None and not self._enregistrer_sous():
            return
        self._enregistrer()
        texte = self._contenu()
        if not texte.strip():
            self._alerte("Le script est vide.")
            return
        lignes = script_mod.decouper(texte)
        if not lignes:
            self._alerte("Le script est vide.")
            return
        self.bandeau = Bandeau(self.conf, lignes, str(self.chemin),
                               on_fermer=self._bandeau_ferme,
                               on_sauver=self._sauver_conf,
                               on_editeur=self._revenir_editeur)
        try:
            position = int(self.conf.get("positions", {}).get(str(self.chemin), 0) or 0)
            if position > 0:
                self.bandeau._aller_ligne(position)
        except (TypeError, ValueError):
            pass
        self.bandeau.show_all()
        self.bandeau.present()
        self._maj_sensibilite()
        # Les deux fenêtres restent indépendantes : l'éditeur ne disparaît pas.

    def _bandeau_ferme(self, bandeau) -> None:
        if self.chemin is not None:
            try:
                self.conf["positions"][str(self.chemin)] = bandeau._ligne_courante()
            except Exception:
                pass
        self.bandeau = None
        self._sauver_conf()
        self._maj_sensibilite()
        self.present()

    def _revenir_editeur(self) -> None:
        """Appelé par le bouton « éditeur » du bandeau (ou Ctrl+E)."""
        self.present()

    def _basculer(self, _bouton=None) -> None:
        """Va au bandeau, et le lance s'il n'est pas encore ouvert."""
        if self.bandeau is not None:
            self.bandeau.present()
            return
        if self.chemin is None and not self._contenu().strip():
            self._message("Ouvre ou crée un script avant de lancer le bandeau.")
            return
        self._demarrer()

    def _rechercher(self, _bouton=None) -> None:
        self.recherche.show()
        self.compteur_recherche.show()
        self.recherche.grab_focus()
        self.recherche.select_region(0, -1)

    def _fermer_recherche(self) -> None:
        """Échap : vide la recherche, cache la barre et rend la main au texte."""
        self.recherche.set_text("")
        self._recherche(self.recherche)  # GTK diffère "search-changed"
        self.recherche.hide()
        self.compteur_recherche.hide()
        self.texte.grab_focus()

    def _saisie_active(self) -> bool:
        """Vrai si le focus est dans l'éditeur ou un champ de saisie."""
        focus = self.get_focus()
        return isinstance(focus, (Gtk.Entry, Gtk.TextView))

    def _on_touche(self, _widget, event):
        nom = Gdk.keyval_name(event.keyval) or ""
        controle = bool(event.state & Gdk.ModifierType.CONTROL_MASK)
        maj = bool(event.state & Gdk.ModifierType.SHIFT_MASK)
        if (nom == "Escape" and self.recherche.get_visible()
                and (self.get_focus() is self.recherche or self.recherche.get_text())):
            getattr(self, TOUCHES_EDITEUR[("Escape", False, False)])()
            return True
        action = action_pour_touche(nom, controle, maj)
        if action is None:
            return False
        if not controle and self._saisie_active():
            # F2/Suppr ne doivent jamais viser la sélection pendant la saisie.
            return False
        getattr(self, action)()
        return True

    def _sauver_conf(self) -> None:
        config.sauver(self.conf)

    # -------------------------------------------------------------- réglages
    def _reglages(self, _bouton=None) -> None:
        dialogue = Reglages(self, self.conf)
        if dialogue.run() == Gtk.ResponseType.OK:
            dialogue.appliquer()
            self._sauver_conf()
            if self.bandeau is not None:
                self.bandeau.conf = self.conf
                self.bandeau._reflow()
                self.bandeau.demarrer_micro() if self.conf["voix"] else self.bandeau.arreter_micro()
        dialogue.destroy()
        self._maj_etat()
        self._maj_statut()

    def _aide(self, _bouton=None) -> None:
        dialogue = Aide(self)
        dialogue.run()
        dialogue.destroy()

    def _message(self, texte: str) -> None:
        """Message d'état temporaire, visible sans dialogue bloquant."""
        if not hasattr(self, "etat"):
            return
        self.etat.set_text(texte)
        if self._message_id is not None:
            GLib.source_remove(self._message_id)
        self._message_id = GLib.timeout_add(5000, self._effacer_message)

    def _effacer_message(self) -> bool:
        self._message_id = None
        self._maj_etat()
        return False

    def _alerte(self, texte: str) -> None:
        dialogue = Gtk.MessageDialog(transient_for=self, modal=True,
                                     message_type=Gtk.MessageType.WARNING,
                                     buttons=Gtk.ButtonsType.CLOSE, text=texte)
        dialogue.run()
        dialogue.destroy()

    # ------------------------------------------------------------------ état
    def _texte_change(self, _buf) -> None:
        self.modifie = etat_modifie(self._contenu(), self._reference)
        recherche = getattr(self, "recherche", None)
        if recherche is not None and recherche.get_text().strip():
            self._recherche(recherche, naviguer=False)
        self._maj_etat()
        self._maj_statut()

    def _curseur_change(self, _buf, _propriete) -> None:
        self._maj_statut()

    def _maj_etat(self) -> None:
        texte = self._contenu()
        mots = compter_mots(texte)
        duree = formater_duree(duree_lecture(texte, self.conf))
        sections = len(script_mod.sections(script_mod.decouper(texte)))
        self.etat.set_text(
            f"{mots} mots · {len(texte)} car. · ~{duree} · {sections} section(s)")
        if audio.pulseaudio_disponible():
            self.info_micro.set_text("PulseAudio · micro prêt")
        else:
            self.info_micro.set_text("PulseAudio absent · vitesse fixe")
        self._maj_sections_combo()
        self._maj_titre()

    def _maj_statut(self) -> None:
        """Mots, durée estimée et ligne du curseur, toujours visibles."""
        if not hasattr(self, "statut_mots"):
            return
        texte = self._contenu()
        buf = self.texte.get_buffer()
        ligne = buf.get_iter_at_mark(buf.get_insert()).get_line() + 1
        self.statut_mots.set_text(f"{compter_mots(texte)} mot(s)")
        self.statut_duree.set_text(
            f"Lecture : ~{formater_duree(duree_lecture(texte, self.conf))}")
        self.statut_ligne.set_text(f"Ligne {ligne}/{buf.get_line_count()}")

    def _maj_titre(self) -> None:
        nom = self.chemin.name if self.chemin else "sans titre"
        titre = f"Promptux — {nom}" + (" *" if self.modifie else "")
        self.set_title(titre)
        self._entete.set_title(titre)
        self._entete.set_subtitle(str(self.chemin) if self.chemin else "")

    # ------------------------------------------------------------------ police
    def _appliquer_police(self) -> None:
        """Applique la taille courante, en pixels, à la zone de texte."""
        police = Pango.FontDescription("DejaVu Sans Mono")
        police.set_absolute_size(self._taille_police * Pango.SCALE)
        self.texte.override_font(police)

    def _ajuster_police(self, delta: int) -> None:
        """Règle la police pour la session seulement (rien n'est sauvegardé)."""
        taille = max(POLICE_EDITEUR_MIN,
                     min(POLICE_EDITEUR_MAX, self._taille_police + delta))
        if taille != self._taille_police:
            self._taille_police = taille
            self._appliquer_police()

    def _molette_texte(self, _texte, event) -> bool:
        geste = "Ctrl+molette" if event.state & Gdk.ModifierType.CONTROL_MASK else "molette"
        if geste not in GESTES_EDITEUR:
            return False
        if event.direction == Gdk.ScrollDirection.UP:
            self._ajuster_police(1)
        elif event.direction == Gdk.ScrollDirection.DOWN:
            self._ajuster_police(-1)
        else:
            return False
        return True

    def _maj_sections_combo(self) -> None:
        if self._maj_sections_en_cours:
            return
        self._maj_sections_en_cours = True
        try:
            actif = self.sections_combo.get_active()
            titres = script_mod.sections(script_mod.decouper(self._contenu()))
            self._index_sections = [index for _titre, index in titres]
            self.sections_combo.remove_all()
            if not titres:
                self.sections_combo.append("0", "Aucune section")
                self.sections_combo.set_active(0)
            else:
                for i, (titre, _index) in enumerate(titres):
                    self.sections_combo.append(str(i), titre)
                self.sections_combo.set_active(
                    min(actif, len(titres) - 1) if actif >= 0 else -1)
        finally:
            self._maj_sections_en_cours = False

    def _section_texte(self, _combo) -> None:
        if self._maj_sections_en_cours:
            return
        index = self.sections_combo.get_active()
        if index is None or index < 0 or index >= len(self._index_sections):
            return
        buf = self.texte.get_buffer()
        ligne = min(self._index_sections[index], buf.get_line_count() - 1)
        iter_ = buf.get_iter_at_line(ligne)
        buf.place_cursor(iter_)
        self.texte.scroll_to_iter(iter_, 0.2, True, 0.0, 0.2)
        self.texte.grab_focus()

    # -------------------------------------------------------------- recherche
    def _recherche(self, _entry, naviguer: bool = True) -> None:
        buf = self.texte.get_buffer()
        tag = buf.get_tag_table().lookup("recherche")
        if tag is None:
            tag = buf.create_tag("recherche", background="#5A4A12", foreground="#FFFFFF")
        buf.remove_tag(tag, buf.get_start_iter(), buf.get_end_iter())
        self._resultats = []
        self._resultat_index = -1
        question = self.recherche.get_text().strip().casefold()
        if not question:
            self._maj_compteur_recherche()
            return
        texte = self._contenu().casefold()
        debut = 0
        while True:
            pos = texte.find(question, debut)
            if pos < 0:
                break
            buf.apply_tag(tag, buf.get_iter_at_offset(pos),
                          buf.get_iter_at_offset(pos + len(question)))
            self._resultats.append(pos)
            debut = pos + max(1, len(question))
        self._resultat_index = 0 if self._resultats else -1
        self._maj_compteur_recherche()
        if self._resultats and naviguer:
            self._naviguer_resultat(0)

    def _maj_compteur_recherche(self) -> None:
        if not hasattr(self, "compteur_recherche"):
            return
        total = len(self._resultats)
        courant = self._resultat_index + 1 if self._resultat_index >= 0 else 0
        self.compteur_recherche.set_text(f"{courant}/{total}")

    def _naviguer_resultat(self, pas: int) -> None:
        self._resultat_index = index_resultat(
            self._resultat_index, len(self._resultats), pas)
        self._maj_compteur_recherche()
        if self._resultat_index < 0:
            return
        buf = self.texte.get_buffer()
        iter_ = buf.get_iter_at_offset(self._resultats[self._resultat_index])
        buf.place_cursor(iter_)
        self.texte.scroll_to_iter(iter_, 0.2, True, 0.0, 0.2)

    def _resultat_recherche(self, maj: bool) -> None:
        """Dispatch Entrée / Maj+Entrée émis par la barre de recherche."""
        getattr(self, TOUCHES_RECHERCHE[("Return", False, maj)])()

    def _resultat_suivant(self, *_a) -> None:
        self._naviguer_resultat(1)

    def _resultat_precedent(self, *_a) -> None:
        self._naviguer_resultat(-1)

    def _fermer(self, *_a):
        if not self._proteger_modifications("Fermer Promptux ?"):
            return True  # annulation : la fenêtre reste ouverte
        self._sauver_conf()
        if self.bandeau is not None:
            self.bandeau.close()
        Gtk.main_quit()
        return False


class Aide(Gtk.Dialog):
    """Aide défilante, dimensionnée pour toujours tenir dans l'écran.

    Un Gtk.MessageDialog grandit avec son texte : une soixantaine de lignes
    dépassait un écran 1280 × 720. Ici le texte est dans une zone défilante,
    bornée à 85 % de la largeur et 80 % de la hauteur utiles.
    """

    def __init__(self, parent):
        super().__init__(title="Aide — raccourcis", transient_for=parent, modal=True)
        self.add_buttons("Fermer", Gtk.ResponseType.CLOSE)

        ecran = Gdk.Screen.get_default()
        if ecran is not None:
            largeur_ecran, hauteur_ecran = zone_utile(ecran)
        else:
            largeur_ecran, hauteur_ecran = 1280, 720
        self.set_default_size(*taille_fenetre_aide(largeur_ecran, hauteur_ecran))

        vue = Gtk.TextView()
        vue.set_editable(False)
        vue.set_cursor_visible(False)
        vue.set_wrap_mode(Gtk.WrapMode.WORD)
        vue.set_left_margin(14)
        vue.set_right_margin(14)
        vue.set_top_margin(10)
        vue.set_bottom_margin(10)
        police = Pango.FontDescription("DejaVu Sans Mono")
        police.set_absolute_size(12 * Pango.SCALE)
        vue.override_font(police)      # les colonnes de touches restent alignées
        vue.get_buffer().set_text(AIDE)

        defil = Gtk.ScrolledWindow()
        defil.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.ALWAYS)
        defil.set_shadow_type(Gtk.ShadowType.IN)
        defil.add(vue)
        self.get_content_area().pack_start(defil, True, True, 0)
        self.show_all()


class DossiersMasques(Gtk.Dialog):
    """Dossiers et scripts cachés de l'affichage, intacts sur le disque."""

    def __init__(self, parent, conf: dict, dossier: Path, on_changer):
        super().__init__(title="Éléments masqués", transient_for=parent, modal=True)
        self.conf = conf
        self.dossier = dossier
        self.on_changer = on_changer
        self.set_default_size(480, 340)
        self.add_buttons("Fermer", Gtk.ResponseType.CLOSE)

        boite = self.get_content_area()
        boite.set_spacing(8)
        boite.set_margin_start(16)
        boite.set_margin_end(16)
        boite.set_margin_top(14)
        boite.set_margin_bottom(14)

        explication = Gtk.Label(
            label=("Ces dossiers et ces scripts existent toujours sur le disque :\n"
                   "ils sont seulement absents de l'explorateur.\n"
                   "Les réafficher ne déplace et ne supprime aucun fichier."),
            xalign=0)
        explication.set_line_wrap(True)
        boite.add(explication)

        self.liste = Gtk.ListBox()
        defil = Gtk.ScrolledWindow()
        defil.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        defil.set_min_content_height(180)
        defil.add(self.liste)
        boite.pack_start(defil, True, True, 0)

        bouton_tout = Gtk.Button(label="Tout réafficher")
        bouton_tout.connect("clicked", self._tout_reafficher)
        boite.pack_start(bouton_tout, False, False, 0)

        self._remplir()
        self.show_all()

    CLES = (("dossiers_masques", "dossier"), ("fichiers_masques", "script"))

    def _remplir(self) -> None:
        for enfant in self.liste.get_children():
            self.liste.remove(enfant)
        entrees = []
        for cle, genre in self.CLES:
            for masque in self.conf.get(cle, []):
                entrees.append((masque, genre))
        if not entrees:
            vide = Gtk.Label(label="Aucun élément masqué.", xalign=0)
            vide.set_margin_top(20)
            vide.set_margin_bottom(20)
            self.liste.add(vide)
        for masque, genre in entrees:
            ligne = Gtk.ListBoxRow()
            boite = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            boite.set_margin_start(10)
            boite.set_margin_end(10)
            boite.set_margin_top(6)
            boite.set_margin_bottom(6)
            try:
                libelle = str(Path(masque).relative_to(self.dossier))
            except ValueError:
                libelle = str(masque)
            etiquette = Gtk.Label(label=f"{genre} · {libelle}", xalign=0)
            etiquette.set_ellipsize(Pango.EllipsizeMode.END)
            etiquette.set_tooltip_text(masque)
            boite.pack_start(etiquette, True, True, 0)
            bouton = Gtk.Button(label="Réafficher")
            bouton.connect("clicked", self._reafficher, masque)
            boite.pack_end(bouton, False, False, 0)
            ligne.add(boite)
            self.liste.add(ligne)
        self.liste.show_all()

    def _reafficher(self, _bouton, masque: str) -> None:
        for cle, _genre in self.CLES:
            masques = self.conf.get(cle, [])
            if masque in masques:
                masques.remove(masque)
        config.sauver(self.conf)
        self._remplir()
        if self.on_changer:
            self.on_changer()

    def _tout_reafficher(self, _bouton) -> None:
        for cle, _genre in self.CLES:
            self.conf[cle] = []
        config.sauver(self.conf)
        self._remplir()
        if self.on_changer:
            self.on_changer()


class Reglages(Gtk.Dialog):
    """Réglages en trois onglets : lecture, apparence, voix."""

    def __init__(self, parent, conf: dict):
        super().__init__(title="Réglages", transient_for=parent, modal=True)
        self.conf = conf
        self.set_default_size(520, 460)
        self.add_buttons("Annuler", Gtk.ResponseType.CANCEL, "Appliquer", Gtk.ResponseType.OK)

        carnet = Gtk.Notebook()
        self.get_content_area().pack_start(carnet, True, True, 0)

        # --- lecture
        page = self._page()
        carnet.append_page(page, Gtk.Label(label="Lecture"))
        self.vitesse = self._spin(page, "Vitesse (px/s)", 10, 200, conf["vitesse"])
        self.ancre = self._spin(page, "Ancre : distance au bord bas (px)", 90, 560, conf["ancre_bas"])
        self.compte = self._spin(page, "Compte à rebours (s)", 0, 10, conf["compte_a_rebours"])
        self.progression = self._case(page, "Afficher la barre de progression", conf["progression"])
        self.survol = self._case(page, "Mettre en pause au survol de la souris", conf["pause_survol"])
        self.commandes = self._combo(page, "Boutons de commande", ("survol", "toujours", "jamais"),
                                     conf["commandes"])
        self.miroir = self._case(page, "Mode miroir", conf["miroir"])

        # --- apparence
        page = self._page()
        carnet.append_page(page, Gtk.Label(label="Apparence"))
        self.police = self._spin(page, "Taille du texte (px)", 18, 64, conf["police"])
        self.interligne = self._spin(page, "Interligne", 12, 20, int(conf["interligne"] * 10), pas=1)
        self.marge = self._spin(page, "Marge latérale (px)", 12, 80, conf["marge_x"])
        self.opacite = self._spin(page, "Opacité du fond (%)", 55, 100, int(conf["opacite_fond"] * 100))
        self.fondu_haut = self._spin(page, "Fondu du haut (px)", 0, 120, conf["fondu_haut"])
        self.fondu_bas = self._spin(page, "Fondu du bas (px)", 0, 80, conf["fondu_bas"])
        self.coul_texte = self._couleur(page, "Couleur du texte", conf["couleur_texte"])
        self.coul_titre = self._couleur(page, "Couleur des titres", conf["couleur_titre"])
        self.coul_fond = self._couleur(page, "Couleur du fond", conf["couleur_fond"])

        # --- voix
        page = self._page()
        carnet.append_page(page, Gtk.Label(label="Voix"))
        self.voix = self._case(page, "Avancer seulement quand je parle", conf["voix"])
        self.source = self._combo_sources(page, conf["source_audio"])
        self.marge_db = self._spin(page, "Marge au-dessus du bruit (dB)", 6, 18, conf["marge_db"])
        self.maintien = self._spin(page, "Maintien après la dernière syllabe (ms)", 200, 900,
                                   conf["maintien_ms"], pas=50)
        self.hysteresis = self._spin(page, "Hystérésis (dB)", 2, 8, conf["hysteresis_db"])

        boite_calib = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        boite_calib.set_margin_start(16)
        boite_calib.set_margin_end(16)
        boite_calib.set_margin_top(6)
        page.add(boite_calib)
        btn = Gtk.Button(label="Calibrer avec le micro…")
        btn.connect("clicked", self._calibrer)
        boite_calib.pack_start(btn, False, False, 0)
        self.calib_info = Gtk.Label(label="", xalign=0)
        self.calib_info.set_line_wrap(True)
        self.calib_info.get_style_context().add_class("dim-label")
        boite_calib.pack_start(self.calib_info, True, True, 0)

        self.show_all()

    # ------------------------------------------------------------ fabriques
    def _page(self) -> Gtk.Box:
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        page.set_margin_start(18)
        page.set_margin_end(18)
        page.set_margin_top(14)
        page.set_margin_bottom(14)
        return page

    def _spin(self, page, libelle: str, bas: int, haut: int, valeur: int, pas: int = 1) -> Gtk.SpinButton:
        ligne = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        etiquette = Gtk.Label(label=libelle, xalign=0)
        ligne.pack_start(etiquette, True, True, 0)
        bouton = Gtk.SpinButton.new_with_range(bas, haut, pas)
        bouton.set_value(valeur)
        ligne.pack_end(bouton, False, False, 0)
        page.pack_start(ligne, False, False, 0)
        return bouton

    def _case(self, page, libelle: str, actif: bool) -> Gtk.Switch:
        ligne = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        etiquette = Gtk.Label(label=libelle, xalign=0)
        ligne.pack_start(etiquette, True, True, 0)
        bouton = Gtk.Switch()
        bouton.set_active(bool(actif))
        ligne.pack_end(bouton, False, False, 0)
        page.pack_start(ligne, False, False, 0)
        return bouton

    def _combo(self, page, libelle: str, valeurs, actif: str) -> Gtk.ComboBoxText:
        ligne = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        ligne.pack_start(Gtk.Label(label=libelle, xalign=0), True, True, 0)
        combo = Gtk.ComboBoxText()
        for v in valeurs:
            combo.append(v, v)
        combo.set_active_id(actif if actif in valeurs else valeurs[0])
        ligne.pack_end(combo, False, False, 0)
        page.pack_start(ligne, False, False, 0)
        return combo

    def _combo_sources(self, page, actif: str) -> Gtk.ComboBoxText:
        ligne = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        ligne.pack_start(Gtk.Label(label="Microphone", xalign=0), True, True, 0)
        combo = Gtk.ComboBoxText()
        combo.append("", "Par défaut")
        for nom, joli in audio.lister_sources():
            combo.append(nom, joli)
        combo.set_active_id(actif or "")
        ligne.pack_end(combo, False, False, 0)
        page.pack_start(ligne, False, False, 0)
        return combo

    def _couleur(self, page, libelle: str, valeur: str) -> Gtk.ColorButton:
        ligne = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        ligne.pack_start(Gtk.Label(label=libelle, xalign=0), True, True, 0)
        rgba = Gdk.RGBA()
        rgba.parse(valeur)
        bouton = Gtk.ColorButton.new_with_rgba(rgba)
        ligne.pack_end(bouton, False, False, 0)
        page.pack_start(ligne, False, False, 0)
        return bouton

    # ------------------------------------------------------------- actions
    def appliquer(self) -> None:
        c = self.conf
        c["vitesse"] = int(self.vitesse.get_value())
        c["ancre_bas"] = int(self.ancre.get_value())
        c["compte_a_rebours"] = int(self.compte.get_value())
        c["progression"] = self.progression.get_active()
        c["pause_survol"] = self.survol.get_active()
        c["commandes"] = self.commandes.get_active_id() or "survol"
        c["miroir"] = self.miroir.get_active()
        c["police"] = int(self.police.get_value())
        c["interligne"] = int(self.interligne.get_value()) / 10.0
        c["marge_x"] = int(self.marge.get_value())
        c["opacite_fond"] = int(self.opacite.get_value()) / 100.0
        c["fondu_haut"] = int(self.fondu_haut.get_value())
        c["fondu_bas"] = int(self.fondu_bas.get_value())
        c["couleur_texte"] = _hexa(self.coul_texte.get_rgba())
        c["couleur_titre"] = _hexa(self.coul_titre.get_rgba())
        c["couleur_fond"] = _hexa(self.coul_fond.get_rgba())
        c["voix"] = self.voix.get_active()
        c["source_audio"] = self.source.get_active_id() or ""
        c["marge_db"] = int(self.marge_db.get_value())
        c["maintien_ms"] = int(self.maintien.get_value())
        c["hysteresis_db"] = int(self.hysteresis.get_value())
        self.conf.update(config.valider(c))

    def _calibrer(self, _bouton) -> None:
        dialogue = Calibration(self, self.conf.get("source_audio", ""))
        if dialogue.run() == Gtk.ResponseType.OK:
            resultat = dialogue.resultat
            if resultat:
                self.marge_db.set_value(resultat["marge_db"])
                self.calib_info.set_text(resultat["texte"])
        dialogue.destroy()


class Calibration(Gtk.Dialog):
    """Mesure le silence puis la parole, et propose une marge."""

    DUREE = 3.0

    def __init__(self, parent, source: str):
        super().__init__(title="Calibration", transient_for=parent, modal=True)
        self.set_default_size(420, 180)
        self.add_buttons("Fermer", Gtk.ResponseType.CLOSE)
        self.resultat = None
        self.micro = audio.Micro(source)
        self.phase = 0
        self.mesures = ([], [])
        self.debut = 0.0
        self.timer = 0

        boite = self.get_content_area()
        boite.set_spacing(10)
        boite.set_margin_start(18)
        boite.set_margin_end(18)
        boite.set_margin_top(16)
        boite.set_margin_bottom(16)
        self.instruction = Gtk.Label(label="Prépare-toi…", xalign=0)
        self.instruction.set_line_wrap(True)
        boite.add(self.instruction)
        self.barre = Gtk.ProgressBar()
        boite.add(self.barre)
        self.detail = Gtk.Label(label="", xalign=0)
        self.detail.set_line_wrap(True)
        self.detail.get_style_context().add_class("dim-label")
        boite.add(self.detail)
        self.show_all()

        if not self.micro.demarrer():
            self.instruction.set_text("Micro indisponible : " + (self.micro.erreur or "erreur inconnue"))
            return
        self.phase = 1
        self.debut = time.monotonic()
        self.instruction.set_text("Reste silencieux 3 secondes…")
        self.timer = GLib.timeout_add(60, self._tick)

    def _tick(self):
        maintenant = time.monotonic()
        blocs = self.micro.pomper()
        for bloc in blocs:
            self.mesures[self.phase - 1].append(audio.niveau_depuis_octets(bloc))
        ecoule = maintenant - self.debut
        self.barre.set_fraction(min(1.0, ecoule / self.DUREE))
        if ecoule < self.DUREE:
            return True

        if self.phase == 1:
            self.phase = 2
            self.debut = maintenant
            self.instruction.set_text("Parle normalement, comme dans ta vidéo…")
            self.barre.set_fraction(0.0)
            return True

        self._terminer()
        return False

    def _terminer(self) -> None:
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        self.micro.arreter()
        bruit, seuil, _trop = audio.calibrer(self.mesures[0] or [0.1], 10)
        parole = sorted(self.mesures[1] or [bruit + 0.2])
        parole_typique = parole[int(len(parole) * 0.5)]
        marge = (parole_typique - bruit) * 30.0      # demi-écart, en dB
        marge = max(6.0, min(18.0, marge))
        self.resultat = {
            "marge_db": int(round(marge)),
            "texte": (f"Bruit : {bruit * 60 - 60:.0f} dBFS · parole : "
                      f"{parole_typique * 60 - 60:.0f} dBFS · marge proposée : {marge:.0f} dB"),
        }
        self.instruction.set_text("Calibration terminée.")
        self.barre.set_fraction(1.0)
        self.detail.set_text(self.resultat["texte"])

    def destroy(self) -> None:
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        self.micro.arreter()
        super().destroy()

"""Rendu du bandeau : texte pré-rendu ligne par ligne, fondus, HUD.

Le texte n'est pas redessiné à chaque image : chaque ligne est rasterisée une
fois dans une petite surface Cairo, puis copiée. C'est ce qui permet de tenir
60 images/s sur un processeur de 2012.
"""
from __future__ import annotations

import bisect
import math
import re
from collections import OrderedDict

import cairo
import gi

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo  # noqa: E402

FAMILLE = "DejaVu Sans"
CACHE_MAX = 80

# Gras et italique en ligne, dans le style du fichier d'origine de l'utilisateur.
_MARKUP = re.compile(r"\*\*(.+?)\*\*|\*([^*]+?)\*", re.DOTALL)


def _enrichir(texte: str, attrs: Pango.AttrList) -> str:
    """Retire `**` et `*` et pose les attributs Pango sur les bonnes plages.

    Pango indexe en octets : on compte donc les octets UTF-8, pas les caractères,
    sinon les accents décaleraient le gras sur les lignes françaises.
    """
    sortie: list[str] = []
    pos_octets = 0
    curseur = 0
    for found in _MARKUP.finditer(texte):
        avant = texte[curseur:found.start()]
        sortie.append(avant)
        pos_octets += len(avant.encode("utf-8"))

        if found.group(1) is not None:
            contenu, attribut = found.group(1), Pango.attr_weight_new(Pango.Weight.BOLD)
        else:
            contenu, attribut = found.group(2), Pango.attr_style_new(Pango.Style.ITALIC)
        fin = pos_octets + len(contenu.encode("utf-8"))
        attribut.start_index = pos_octets
        attribut.end_index = fin
        attrs.insert(attribut)
        sortie.append(contenu)
        pos_octets = fin
        curseur = found.end()
    sortie.append(texte[curseur:])
    return "".join(sortie)


# ------------------------------------------------------------------- couleurs

def couleur(hexa: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = (hexa or "#FFFFFF").lstrip("#")
    if len(h) == 8:
        h = h[:6]
    if len(h) != 6:
        h = "FFFFFF"
    try:
        r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    except ValueError:
        r = g = b = 1.0
    return r, g, b, max(0.0, min(1.0, alpha))


def _g16(valeur: float) -> int:
    return int(max(0.0, min(1.0, valeur)) * 65535)


# --------------------------------------------------------------------- texte

class TexteRendu:
    """Met en page les lignes et garde en cache les lignes déjà rasterisées."""

    def __init__(self, lignes: list[dict], largeur: int, police: int,
                 interligne: float, marge_x: int,
                 couleur_texte: str, couleur_titre: str):
        self.largeur = max(120, int(largeur))
        self.police = max(8, int(police))
        self.interligne = max(1.0, float(interligne))
        self.marge_x = max(0, int(marge_x))
        self.couleur_texte = couleur_texte
        self.couleur_titre = couleur_titre

        self._ctx = PangoCairo.font_map_get_default().create_context()
        self._cache: OrderedDict[int, cairo.ImageSurface] = OrderedDict()
        self._source = lignes
        self.blocs: list[dict] = []
        self._ys: list[float] = []
        self.hauteur = 0.0
        self._mesurer()

    # ------------------------------------------------------------- mise en page
    def _espacement(self) -> int:
        return int(self.police * (self.interligne - 1.0) * Pango.SCALE)

    def _layout(self, texte: str, taille: int, gras: bool, coul: str) -> Pango.Layout:
        lay = Pango.Layout(self._ctx)
        lay.set_width(max(40, self.largeur - 2 * self.marge_x) * Pango.SCALE)
        lay.set_wrap(Pango.WrapMode.WORD_CHAR)
        lay.set_alignment(Pango.Alignment.CENTER)
        lay.set_spacing(self._espacement())
        attrs = Pango.AttrList()
        attrs.insert(Pango.attr_family_new(FAMILLE))
        attrs.insert(Pango.attr_size_new_absolute(int(taille * Pango.SCALE)))
        r, g, b, _a = couleur(coul)
        attrs.insert(Pango.attr_foreground_new(_g16(r), _g16(g), _g16(b)))
        if gras:
            attrs.insert(Pango.attr_weight_new(Pango.Weight.BOLD))
        texte = _enrichir(texte, attrs)
        lay.set_attributes(attrs)
        lay.set_text(texte, -1)
        return lay

    def _mesurer(self) -> None:
        y = 0.0
        for i, ligne in enumerate(self._source):
            if ligne.get("type") == "vide":
                h = self.police * 0.45
                self.blocs.append({"y": y, "h": h, "vide": True, "index": i})
                y += h
                continue
            typ = ligne.get("type")
            titre = typ == "titre"
            taille = int(self.police * 0.82) if titre else self.police
            coul = self.couleur_titre if titre else self.couleur_texte
            texte = ligne.get("texte", "")
            if typ == "liste":
                texte = "•  " + texte
            elif typ == "citation":
                texte = "« " + texte + " »"
            lay = self._layout(texte, taille, titre, coul)
            _w, h = lay.get_pixel_size()
            marge_avant = self.police * 0.45 if titre else 0.0
            bloc_h = h + (self._espacement() / Pango.SCALE if lay.get_line_count() == 1 else 0)
            self.blocs.append({
                "y": y + marge_avant,
                "h": bloc_h,
                "vide": False,
                "index": i,
                "texte": texte,
                "taille": taille,
                "gras": titre,
                "couleur": coul,
            })
            y += marge_avant + bloc_h
        self.hauteur = max(1.0, y)
        self._ys = [b["y"] for b in self.blocs]

    # ------------------------------------------------------------------ cache
    def surface(self, position: int) -> cairo.ImageSurface | None:
        bloc = self.blocs[position]
        if bloc["vide"]:
            return None
        surf = self._cache.get(position)
        if surf is not None:
            self._cache.move_to_end(position)
            return surf

        largeur = self.largeur
        hauteur = max(1, int(round(bloc["h"])))
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, largeur, hauteur)
        cr = cairo.Context(surf)
        cr.set_operator(cairo.OPERATOR_SOURCE)
        cr.set_source_rgba(0, 0, 0, 0)
        cr.paint()
        cr.set_operator(cairo.OPERATOR_OVER)
        lay = self._layout(bloc["texte"], bloc["taille"], bloc["gras"], bloc["couleur"])
        cr.move_to(self.marge_x, 0)
        PangoCairo.show_layout(cr, lay)

        self._cache[position] = surf
        while len(self._cache) > CACHE_MAX:
            self._cache.popitem(last=False)
        return surf

    def vider_cache(self) -> None:
        self._cache.clear()

    # ------------------------------------------------------------------ dessin
    def dessiner(self, cr: cairo.Context, hauteur_fenetre: int,
                 offset: float, ancre: int, miroir: bool = False) -> None:
        base = hauteur_fenetre - ancre - offset
        if not self.blocs:
            return

        debut = max(0, bisect.bisect_left(self._ys, -base - 400) - 1)
        cr.save()
        if miroir:
            cr.translate(self.largeur, 0)
            cr.scale(-1, 1)
        for position in range(debut, len(self.blocs)):
            bloc = self.blocs[position]
            y = base + bloc["y"]
            if y > hauteur_fenetre:
                break
            if y + bloc["h"] < 0:
                continue
            surf = self.surface(position)
            if surf is None:
                continue
            cr.save()
            cr.rectangle(0, y, self.largeur, bloc["h"])
            cr.clip()
            cr.set_source_surface(surf, 0, y)
            cr.paint()
            cr.restore()
        cr.restore()

    def y_ligne(self, position: int) -> float:
        if 0 <= position < len(self.blocs):
            return self.blocs[position]["y"]
        return self.hauteur

    def offset_max(self, ancre: int) -> float:
        return max(0.0, self.hauteur - ancre + self.police * 0.6)


# ----------------------------------------------------------------------- HUD

def chemin_arrondi(cr: cairo.Context, x: float, y: float, w: float, h: float, r: float) -> None:
    r = max(0.0, min(r, w / 2, h / 2))
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    cr.close_path()


def dessiner_fond(cr, w, h, coul_fond: str, opacite: float, rayon: float = 18.0) -> None:
    r, g, b, _a = couleur(coul_fond)
    chemin_arrondi(cr, 0, 0, w, h, rayon)
    cr.set_source_rgba(r, g, b, opacite)
    cr.fill()


def dessiner_fondus(cr, w, h, coul_fond: str, opacite: float,
                    fondu_haut: int, fondu_bas: int) -> None:
    r, g, b, _a = couleur(coul_fond)
    if fondu_haut > 0:
        grad = cairo.LinearGradient(0, 0, 0, fondu_haut)
        grad.add_color_stop_rgba(0, r, g, b, opacite)
        grad.add_color_stop_rgba(1, r, g, b, 0)
        cr.set_source(grad)
        cr.rectangle(0, 0, w, fondu_haut)
        cr.fill()
    if fondu_bas > 0:
        grad = cairo.LinearGradient(0, h - fondu_bas, 0, h)
        grad.add_color_stop_rgba(0, r, g, b, 0)
        grad.add_color_stop_rgba(1, r, g, b, opacite)
        cr.set_source(grad)
        cr.rectangle(0, h - fondu_bas, w, fondu_bas)
        cr.fill()


def dessiner_jauge(cr, w, niveau: float, parle: bool, coul_accent: str) -> None:
    """Barre de 3 px en haut : largeur = volume, blanche quand on parle."""
    r, g, b, _a = couleur(coul_accent)
    largeur = max(0.0, min(1.0, niveau)) * (w * 0.9)
    if largeur < 2:
        return
    cr.set_source_rgba(r, g, b, 0.95 if parle else 0.35)
    chemin_arrondi(cr, (w - largeur) / 2, 0, largeur, 3, 1.5)
    cr.fill()


def _icone_pause(cr, x, y, t, coul):
    cr.set_source_rgba(*coul)
    chemin_arrondi(cr, x + t * 0.22, y + t * 0.18, t * 0.20, t * 0.64, t * 0.06)
    cr.fill()
    chemin_arrondi(cr, x + t * 0.58, y + t * 0.18, t * 0.20, t * 0.64, t * 0.06)
    cr.fill()


def _icone_lecture(cr, x, y, t, coul):
    cr.set_source_rgba(*coul)
    cr.move_to(x + t * 0.30, y + t * 0.16)
    cr.line_to(x + t * 0.80, y + t * 0.50)
    cr.line_to(x + t * 0.30, y + t * 0.84)
    cr.close_path()
    cr.fill()


def _icone_saut(cr, x, y, t, coul, sens: int):
    cr.set_source_rgba(*coul)
    for decalage in (0.0, 0.26):
        base = x + t * (0.22 + decalage)
        if sens > 0:
            cr.move_to(base, y + t * 0.18)
            cr.line_to(base + t * 0.26, y + t * 0.50)
            cr.line_to(base, y + t * 0.82)
        else:
            cr.move_to(base + t * 0.26, y + t * 0.18)
            cr.line_to(base, y + t * 0.50)
            cr.line_to(base + t * 0.26, y + t * 0.82)
        cr.close_path()
        cr.fill()


def _icone_moins(cr, x, y, t, coul, plus: bool = False):
    cr.set_source_rgba(*coul)
    cr.set_line_width(max(2.0, t * 0.09))
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(x + t * 0.28, y + t * 0.5)
    cr.line_to(x + t * 0.72, y + t * 0.5)
    cr.stroke()
    if plus:
        cr.move_to(x + t * 0.5, y + t * 0.28)
        cr.line_to(x + t * 0.5, y + t * 0.72)
        cr.stroke()


def _icone_debut(cr, x, y, t, coul):
    cr.set_source_rgba(*coul)
    cr.set_line_width(max(2.0, t * 0.08))
    cr.arc(x + t * 0.52, y + t * 0.50, t * 0.24, -math.pi * 0.9, math.pi * 0.75)
    cr.stroke()
    cr.move_to(x + t * 0.28, y + t * 0.50)
    cr.line_to(x + t * 0.18, y + t * 0.36)
    cr.line_to(x + t * 0.40, y + t * 0.34)
    cr.close_path()
    cr.fill()


def _icone_taille(cr, x, y, t, coul):
    cr.set_source_rgba(*coul)
    cr.set_line_width(max(1.6, t * 0.07))
    cr.rectangle(x + t * 0.22, y + t * 0.24, t * 0.44, t * 0.40)
    cr.stroke()
    cr.move_to(x + t * 0.20, y + t * 0.72)
    cr.line_to(x + t * 0.80, y + t * 0.72)
    cr.stroke()


def _icone_fermer(cr, x, y, t, coul):
    cr.set_source_rgba(*coul)
    cr.set_line_width(max(1.8, t * 0.09))
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    cr.move_to(x + t * 0.32, y + t * 0.32)
    cr.line_to(x + t * 0.68, y + t * 0.68)
    cr.move_to(x + t * 0.68, y + t * 0.32)
    cr.line_to(x + t * 0.32, y + t * 0.68)
    cr.stroke()


def _icone_editeur(cr, x, y, t, coul):
    cr.set_source_rgba(*coul)
    cr.set_line_width(max(1.5, t * 0.075))
    cr.rectangle(x + t * 0.20, y + t * 0.22, t * 0.60, t * 0.54)
    cr.stroke()
    cr.move_to(x + t * 0.20, y + t * 0.40)
    cr.line_to(x + t * 0.80, y + t * 0.40)
    cr.stroke()


def dessiner_actions_fixes(cr, w, _h, alpha: float, coul: str, avec_editeur: bool = True):
    """Boutons toujours présents en haut à droite : éditeur (si présent) et fermer."""
    blanc = couleur(coul, max(0.35, min(1.0, alpha)))
    fond = couleur("#000000", 0.35 * max(0.35, alpha))
    zones = []
    actions = [("editeur", w - 56, _icone_editeur), ("fermer", w - 30, _icone_fermer)]
    if not avec_editeur:
        actions = [("fermer", w - 30, _icone_fermer)]
    for action, x, icone in actions:
        chemin_arrondi(cr, x, 8, 22, 22, 6)
        cr.set_source_rgba(*fond)
        cr.fill()
        icone(cr, x, 8, 22, blanc)
        zones.append((x, 8, 22, 22, action))
    return zones


def dessiner_grip(cr, w, h, alpha: float, coul: str) -> None:
    """Petite poignée discrète en bas à droite : indique qu'on peut redimensionner."""
    if alpha <= 0.02:
        return
    r, g, b, _a = couleur(coul)
    cr.set_source_rgba(r, g, b, 0.35 * max(0.3, alpha))
    cr.set_line_width(1.4)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for decalage in (4, 9, 14):
        cr.move_to(w - decalage - 1, h - 3)
        cr.line_to(w - 3, h - decalage - 1)
        cr.stroke()


BOUTONS = (
    ("debut", 44),
    ("reculer", 44),
    ("pause", 50),
    ("avancer", 44),
    ("moins", 38),
    ("vitesse", 46),
    ("plus", 38),
    ("taille", 40),
)


def dessiner_commandes(cr, w, h, en_lecture: bool, vitesse: int, alpha: float,
                       coul_texte: str, coul_fond: str) -> list[tuple[float, float, float, float, str]]:
    """Barre de commandes en haut au centre. Renvoie les zones cliquables."""
    if alpha <= 0.02:
        return []
    total = sum(b[1] for b in BOUTONS) + 6 * (len(BOUTONS) - 1)
    x0 = (w - total) / 2
    y0 = 9.0
    hauteur = 38.0

    cr.save()
    cr.push_group()
    chemin_arrondi(cr, x0 - 8, y0 - 4, total + 16, hauteur + 8, 12)
    r, g, b, _a = couleur(coul_fond)
    # Presque opaque : le texte déjà lu ne doit pas traverser la barre.
    cr.set_source_rgba(r, g, b, 0.97)
    cr.fill()

    blanc = couleur(coul_texte, 0.92)
    zones = []
    x = x0
    for nom, largeur in BOUTONS:
        cy = y0 + hauteur / 2
        if nom == "pause":
            if en_lecture:
                _icone_pause(cr, x, y0 + 4, hauteur - 8, blanc)
            else:
                _icone_lecture(cr, x, y0 + 4, hauteur - 8, blanc)
        elif nom == "reculer":
            _icone_saut(cr, x, y0 + 6, hauteur - 12, blanc, -1)
        elif nom == "avancer":
            _icone_saut(cr, x, y0 + 6, hauteur - 12, blanc, 1)
        elif nom == "moins":
            _icone_moins(cr, x, y0 + 6, hauteur - 12, blanc)
        elif nom == "plus":
            _icone_moins(cr, x, y0 + 6, hauteur - 12, blanc, plus=True)
        elif nom == "debut":
            _icone_debut(cr, x, y0 + 6, hauteur - 12, blanc)
        elif nom == "taille":
            _icone_taille(cr, x, y0 + 6, hauteur - 12, blanc)
        elif nom == "vitesse":
            cr.set_source_rgba(*blanc)
            lay = Pango.Layout(PangoCairo.font_map_get_default().create_context())
            attrs = Pango.AttrList()
            attrs.insert(Pango.attr_family_new(FAMILLE))
            attrs.insert(Pango.attr_size_new_absolute(13 * Pango.SCALE))
            lay.set_attributes(attrs)
            lay.set_text(str(int(vitesse)), -1)
            lw, lh = lay.get_pixel_size()
            cr.move_to(x + (largeur - lw) / 2, cy - lh / 2)
            PangoCairo.show_layout(cr, lay)
        zones.append((x, y0, largeur, hauteur, nom))
        x += largeur + 6

    cr.pop_group_to_source()
    cr.paint_with_alpha(max(0.0, min(1.0, alpha)))
    cr.restore()
    return zones


def dessiner_compte(cr, w, h, reste: int, coul_accent: str) -> None:
    r, g, b, _a = couleur(coul_accent)
    cr.set_source_rgba(r, g, b, 0.95)
    lay = Pango.Layout(PangoCairo.font_map_get_default().create_context())
    attrs = Pango.AttrList()
    attrs.insert(Pango.attr_family_new(FAMILLE))
    attrs.insert(Pango.attr_size_new_absolute(int(min(h * 0.5, 96)) * Pango.SCALE))
    attrs.insert(Pango.attr_weight_new(Pango.Weight.BOLD))
    lay.set_attributes(attrs)
    lay.set_text(str(max(1, reste)), -1)
    lw, lh = lay.get_pixel_size()
    cr.move_to((w - lw) / 2, (h - lh) / 2)
    PangoCairo.show_layout(cr, lay)


def dessiner_progression(cr, w, h, fraction: float, coul_accent: str) -> None:
    r, g, b, _a = couleur(coul_accent, 0.55)
    cr.set_source_rgba(r, g, b, 0.55)
    cr.rectangle(0, h - 2, max(0.0, min(1.0, fraction)) * w, 2)
    cr.fill()


def dessiner_defilement(cr, w, h, offset: float, maximum: float,
                        visibilite: float, coul_accent: str):
    """Barre de défilement verticale à droite ; renvoie sa géométrie.

    La géométrie renvoyée sert au bandeau pour transformer un clic/glisser en
    position de lecture. Aucun état n'est conservé ici : le dessin est pur.
    """
    x = w - 7.0
    y0, y1 = 40.0, max(48.0, h - 16.0)
    long = y1 - y0
    if long < 40:
        return None
    taille = max(26.0, long * max(0.08, min(1.0, visibilite)))
    pos = max(0.0, min(1.0, offset / maximum)) if maximum > 0 else 0.0
    y = y0 + pos * (long - taille)
    r, g, b, _a = couleur(coul_accent)
    cr.set_source_rgba(r, g, b, 0.16)
    chemin_arrondi(cr, x, y0, 4, long, 2)
    cr.fill()
    cr.set_source_rgba(r, g, b, 0.55)
    chemin_arrondi(cr, x, y, 4, taille, 2)
    cr.fill()
    return {"x": x, "y0": y0, "y1": y1, "long": long, "taille": taille}


def dessiner_repere(cr, w, h, x_cam: float, coul_accent: str, alpha: float) -> None:
    if alpha <= 0.02:
        return
    r, g, b, _a = couleur(coul_accent)
    cr.set_source_rgba(r, g, b, 0.75 * alpha)
    x = max(8.0, min(w - 8.0, x_cam))
    cr.move_to(x - 7, h)
    cr.line_to(x + 7, h)
    cr.line_to(x, h - 9)
    cr.close_path()
    cr.fill()


def dessiner_texte_coin(cr, x, y, texte: str, coul: str, alpha: float, taille: int = 11) -> None:
    r, g, b, _a = couleur(coul)
    cr.set_source_rgba(r, g, b, alpha)
    lay = Pango.Layout(PangoCairo.font_map_get_default().create_context())
    attrs = Pango.AttrList()
    attrs.insert(Pango.attr_family_new(FAMILLE))
    attrs.insert(Pango.attr_size_new_absolute(taille * Pango.SCALE))
    lay.set_attributes(attrs)
    lay.set_text(texte, -1)
    cr.move_to(x, y)
    PangoCairo.show_layout(cr, lay)

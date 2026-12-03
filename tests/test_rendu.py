"""Tests de l'interprétation du Markdown en attributs Pango."""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import gi  # noqa: E402

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango  # noqa: E402

import rendu  # noqa: E402


class TestEnrichir(unittest.TestCase):
    def appliquer(self, texte):
        attrs = Pango.AttrList()
        net = rendu._enrichir(texte, attrs)
        return net, list(attrs.get_attributes())

    def test_sans_markup(self):
        net, attrs = self.appliquer("texte simple")
        self.assertEqual(net, "texte simple")
        self.assertEqual(attrs, [])

    def test_gras(self):
        net, attrs = self.appliquer("bonjour **monde**")
        self.assertEqual(net, "bonjour monde")
        self.assertEqual(len(attrs), 1)
        self.assertEqual(attrs[0].start_index, 8)
        self.assertEqual(attrs[0].end_index, 13)

    def test_italique(self):
        net, attrs = self.appliquer("un *peu* italique")
        self.assertEqual(net, "un peu italique")
        self.assertEqual(len(attrs), 1)

    def test_accents_decalent_les_octets(self):
        # 'é' = 2 octets : 'très ' fait 6 octets, pas 5 caractères.
        net, attrs = self.appliquer("très **important**")
        self.assertEqual(net, "très important")
        self.assertEqual(attrs[0].start_index, 6)

    def test_deux_marqueurs(self):
        net, attrs = self.appliquer("**A** et *B*")
        self.assertEqual(net, "A et B")
        self.assertEqual(len(attrs), 2)

    def test_etoile_isolee(self):
        net, attrs = self.appliquer("2 * 3 = 6")
        self.assertEqual(net, "2 * 3 = 6")
        self.assertEqual(attrs, [])


class TestMiseEnPage(unittest.TestCase):
    def construire(self, lignes):
        return rendu.TexteRendu(lignes, 900, 28, 1.55, 28, "#F2F2F2", "#FFB86B")

    def test_types_de_lignes(self):
        lignes = [
            {"type": "titre", "texte": "Titre", "index": 0},
            {"type": "liste", "texte": "premier", "index": 1},
            {"type": "citation", "texte": "citation", "index": 2},
            {"type": "corps", "texte": "du texte", "index": 3},
            {"type": "vide", "texte": "", "index": 4},
        ]
        t = self.construire(lignes)
        self.assertEqual(len(t.blocs), 5)
        self.assertTrue(t.blocs[1]["texte"].startswith("•"))
        self.assertTrue(t.blocs[2]["texte"].startswith("«"))
        self.assertTrue(t.blocs[4]["vide"])
        self.assertGreater(t.hauteur, 100)

    def test_offset_max(self):
        t = self.construire([{"type": "corps", "texte": f"ligne {i}", "index": i}
                             for i in range(20)])
        self.assertGreater(t.offset_max(160), 100)
        self.assertLessEqual(t.offset_max(160), t.hauteur)

    def test_cache_borne(self):
        t = self.construire([{"type": "corps", "texte": f"ligne {i}", "index": i}
                             for i in range(120)])
        for i in range(120):
            t.surface(i)
        self.assertLessEqual(len(t._cache), rendu.CACHE_MAX)


if __name__ == "__main__":
    unittest.main()

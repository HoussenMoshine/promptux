"""État du bandeau : image propre, reprise de ligne, sauvegarde à la pause.

Tests sans affichage : aucun widget n'est créé, seules les fonctions pures
des modules bandeau et config sont exercées.
"""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import bandeau  # noqa: E402
import config  # noqa: E402


class TestImagePropre(unittest.TestCase):
    def test_commandes_jamais_sans_progression(self):
        conf = config.valider({"commandes": "jamais", "progression": False})
        self.assertTrue(bandeau.image_propre(conf))
        self.assertEqual(bandeau.overlays_visibles(conf), frozenset())
        self.assertFalse(bandeau.afficher_overlays(conf))

    def test_overlays_presents_sinon(self):
        reglages = ({"commandes": "survol"},
                    {"commandes": "jamais", "progression": True})
        for brut in reglages:
            conf = config.valider(brut)
            self.assertFalse(bandeau.image_propre(conf))
            self.assertEqual(bandeau.overlays_visibles(conf), bandeau.OVERLAYS)

    def test_raccourci_h_bascule(self):
        conf = config.valider({"commandes": "jamais"})
        self.assertEqual(bandeau.overlays_visibles(conf, True), bandeau.OVERLAYS)
        self.assertEqual(bandeau.overlays_visibles(conf, False), frozenset())
        self.assertTrue(bandeau.afficher_overlays(conf, True))
        self.assertFalse(bandeau.afficher_overlays(conf, False))


class TestRestauration(unittest.TestCase):
    def test_ligne_bornee_au_nombre_de_lignes(self):
        conf = config.valider({"positions": {"/tmp/script.md": 40}})
        self.assertEqual(config.ligne_pour(conf, "/tmp/script.md", 10), 9)
        self.assertEqual(config.ligne_pour(conf, "/tmp/script.md", 1), 0)

    def test_ligne_negative_ou_invalide(self):
        conf = config.valider({"positions": {"/tmp/script.md": -3}})
        self.assertEqual(config.ligne_pour(conf, "/tmp/script.md", 12), 0)
        brut = {"positions": {"/tmp/script.md": "pas un nombre"}}
        self.assertEqual(config.ligne_pour(brut, "/tmp/script.md", 12), 0)

    def test_chemin_sans_position(self):
        conf = config.valider({})
        self.assertEqual(config.ligne_pour(conf, "/tmp/autre.md", 12), 0)

    def test_texte_vide(self):
        conf = {"positions": {"/tmp/script.md": 5}}
        self.assertEqual(config.ligne_pour(conf, "/tmp/script.md", 0), 0)

    def test_reprise_sans_compte_a_rebours(self):
        self.assertFalse(bandeau.compte_au_demarrage(4))
        self.assertTrue(bandeau.compte_au_demarrage(0))


class TestSauvegardePause(unittest.TestCase):
    def test_passage_en_pause_declenche_sauvegarde(self):
        self.assertEqual(bandeau.bascule_pause("lecture"), ("pause", True))
        self.assertEqual(bandeau.bascule_pause("compte"), ("pause", True))

    def test_reprise_et_autres_etats_ne_declenchent_pas(self):
        self.assertEqual(bandeau.bascule_pause("pause"), ("lecture", False))
        self.assertEqual(bandeau.bascule_pause("fini"), ("lecture", False))
        self.assertEqual(bandeau.bascule_pause("pret"), ("lecture", False))

    def test_ligne_enregistree_bornee(self):
        positions = {"/tmp/script.md": 0, "/tmp/autre.md": 7}
        apres = config.positions_avec_ligne(positions, "/tmp/script.md", 99, 12)
        self.assertEqual(apres["/tmp/script.md"], 11)
        self.assertEqual(apres["/tmp/autre.md"], 7)
        self.assertEqual(positions["/tmp/script.md"], 0)
        self.assertEqual(config.ligne_pour({"positions": apres}, "/tmp/script.md", 12), 11)

    def test_sans_chemin_rien_enregistre(self):
        positions = {"/tmp/script.md": 3}
        self.assertEqual(config.positions_avec_ligne(positions, "", 8, 20), positions)


if __name__ == "__main__":
    unittest.main()

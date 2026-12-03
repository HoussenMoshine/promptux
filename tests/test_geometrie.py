"""Tests de la géométrie du bandeau."""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import geometrie  # noqa: E402

ZONE = [0, 0, 1280, 680]


class TestBorner(unittest.TestCase):
    def test_trop_grand(self):
        self.assertEqual(geometrie.borner([0, 0, 2000, 2000], ZONE), [0, 0, 1280, 680])

    def test_trop_petit(self):
        r = geometrie.borner([10, 10, 100, 50], ZONE)
        self.assertEqual(r[2:], list(geometrie.TAILLE_MIN))

    def test_hors_ecran(self):
        r = geometrie.borner([-200, 900, 900, 250], ZONE)
        self.assertGreaterEqual(r[0], 0)
        self.assertLessEqual(r[1] + r[3], 680)


class TestBords(unittest.TestCase):
    def test_coin(self):
        self.assertEqual(geometrie.bord_sous_pointeur([100, 100, 400, 200], 102, 102), "nw")
        self.assertEqual(geometrie.bord_sous_pointeur([100, 100, 400, 200], 498, 298), "se")

    def test_bord_simple(self):
        self.assertEqual(geometrie.bord_sous_pointeur([100, 100, 400, 200], 105, 200), "w")
        self.assertEqual(geometrie.bord_sous_pointeur([100, 100, 400, 200], 300, 103), "n")

    def test_centre(self):
        self.assertIsNone(geometrie.bord_sous_pointeur([100, 100, 400, 200], 300, 200))

    def test_exterieur(self):
        self.assertIsNone(geometrie.bord_sous_pointeur([100, 100, 400, 200], 50, 50))


class TestRedimensionner(unittest.TestCase):
    def test_bord_droit(self):
        self.assertEqual(geometrie.redimensionner([100, 100, 500, 200], "e", 50, 0, ZONE),
                         [100, 100, 550, 200])

    def test_bord_haut_garde_le_bas(self):
        r = geometrie.redimensionner([100, 300, 400, 200], "n", 0, -50, ZONE)
        self.assertEqual(r[1], 250)
        self.assertEqual(r[1] + r[3], 500)      # bas inchangé

    def test_bord_bas(self):
        r = geometrie.redimensionner([100, 300, 400, 200], "s", 0, 30, ZONE)
        self.assertEqual(r[3], 230)

    def test_largeur_minimale(self):
        r = geometrie.redimensionner([100, 100, 480, 200], "e", -400, 0, ZONE)
        self.assertEqual(r[2], geometrie.TAILLE_MIN[0])

    def test_reste_dans_la_zone(self):
        r = geometrie.redimensionner([0, 0, 1280, 680], "e", 500, 0, ZONE)
        self.assertEqual(r[0] + r[2], 1280)


class TestDeplacerEtAimanter(unittest.TestCase):
    def test_deplacer(self):
        self.assertEqual(geometrie.deplacer([100, 100, 400, 200], 10, 20, ZONE),
                         [110, 120, 400, 200])

    def test_deplacer_borne(self):
        r = geometrie.deplacer([0, 0, 400, 200], -50, -50, ZONE)
        self.assertEqual(r[:2], [0, 0])

    def test_aimant_bas(self):
        r = geometrie.aimanter([100, 434, 400, 250], ZONE)
        self.assertEqual(r[1] + r[3], 680)

    def test_aimant_gauche(self):
        r = geometrie.aimanter([5, 100, 400, 200], ZONE)
        self.assertEqual(r[0], 0)

    def test_pas_daimant_au_centre(self):
        r = geometrie.aimanter([300, 300, 400, 200], ZONE)
        self.assertEqual(r, [300, 300, 400, 200])


class TestPresetsEtAncre(unittest.TestCase):
    def test_preset_m(self):
        r = geometrie.preset("M", ZONE)
        self.assertEqual(r[2], 900)
        self.assertEqual(r[3], 250)
        self.assertEqual(r[1] + r[3], 680)
        self.assertAlmostEqual(r[0] + r[2] / 2, 640, delta=1)

    def test_preset_borne_par_la_zone(self):
        r = geometrie.preset("L", [0, 0, 800, 400])
        self.assertLessEqual(r[2], 800)
        self.assertLessEqual(r[3], 400)

    def test_ancre_normale(self):
        self.assertEqual(geometrie.ancre_effective(160, 250), 160)

    def test_ancre_bornee(self):
        self.assertEqual(geometrie.ancre_effective(300, 250), 160)
        self.assertEqual(geometrie.ancre_effective(10, 250), 60)

    def test_camera(self):
        self.assertEqual(geometrie.camera_x(ZONE, 0.5), 640)
        self.assertEqual(geometrie.camera_x(ZONE, 0.0), 0)


if __name__ == "__main__":
    unittest.main()

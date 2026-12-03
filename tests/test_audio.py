"""Tests de la détection de parole, sans microphone."""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import audio  # noqa: E402


class TestNiveaux(unittest.TestCase):
    def test_silence(self):
        self.assertAlmostEqual(audio.niveau_depuis_rms(0.0), 0.0)

    def test_pleine_echelle(self):
        self.assertAlmostEqual(audio.niveau_depuis_rms(1.0), 1.0)

    def test_moitie(self):
        # -6 dBFS → 0,9 sur l'échelle -60..0
        self.assertAlmostEqual(audio.niveau_depuis_rms(0.5), 0.9, places=2)

    def test_rms_octets(self):
        import array
        a = array.array("h", [16384] * 100)
        self.assertAlmostEqual(audio.rms_depuis_octets(a.tobytes()), 0.5, places=3)

    def test_rms_vide(self):
        self.assertEqual(audio.rms_depuis_octets(b""), 0.0)


class TestDetecteur(unittest.TestCase):
    def setUp(self):
        self.d = audio.Detecteur(marge_db=10, maintien_ms=450, hysteresis_db=4)

    def nourrir(self, niveau, t, n=1, pas=0.1):
        for i in range(n):
            self.d.traiter(niveau, t + i * pas)

    def test_silence_ne_parle_pas(self):
        for i in range(30):
            self.d.traiter(0.10, i * 0.1)
        self.assertFalse(self.d.parle)

    def test_parle_sur_son_fort(self):
        self.nourrir(0.10, 0.0, 20)
        self.d.traiter(0.60, 2.0)
        self.assertTrue(self.d.parle)

    def test_maintien(self):
        self.nourrir(0.10, 0.0, 20)
        self.d.traiter(0.60, 2.0)          # dernier son fort à t = 2,0
        self.assertTrue(self.d.parle)
        self.d.traiter(0.10, 2.3)          # 0,3 s après : on tient
        self.assertTrue(self.d.parle)
        self.d.traiter(0.10, 2.6)          # 0,6 s après : fini
        self.assertFalse(self.d.parle)

    def test_hysteresis_evite_oscillation(self):
        self.nourrir(0.10, 0.0, 20)
        self.d.traiter(0.60, 2.0)
        ouvre = self.d.seuil_ouvre
        self.d.traiter(ouvre - 0.01, 2.1)
        self.assertTrue(self.d.parle)      # sous le seuil d'ouverture, mais au-dessus du fermé
        self.assertLess(self.d.seuil_ferme, self.d.seuil_ouvre)

    def test_bruit_qui_monte(self):
        for i in range(100):
            self.d.traiter(0.10, i * 0.1)
        seuil_bas = self.d.seuil_ouvre
        for i in range(100):
            self.d.traiter(0.30, 10.0 + i * 0.1)
        self.assertGreater(self.d.seuil_ouvre, seuil_bas)

    def test_le_bruit_ne_saute_pas_d_un_coup(self):
        """Le plancher suit le bruit avec inertie : 1 s de bruit ne le change pas."""
        for i in range(100):
            self.d.traiter(0.10, i * 0.1)
        avant = self.d.seuil_ouvre
        for i in range(10):
            self.d.traiter(0.30, 10.0 + i * 0.1)
        self.assertAlmostEqual(self.d.seuil_ouvre, avant, places=6)

    def test_seuil_borne(self):
        self.nourrir(0.0, 0.0, 30)
        self.assertGreaterEqual(self.d.seuil_ouvre, audio.SEUIL_PLANCHER)


class TestCalibration(unittest.TestCase):
    def test_silence_propre(self):
        bruit, seuil, trop = audio.calibrer([0.10] * 30 + [0.12] * 5)
        self.assertFalse(trop)
        self.assertAlmostEqual(bruit, 0.12, places=3)
        self.assertGreater(seuil, bruit)

    def test_clic_isole_ignore(self):
        mesures = [0.10] * 28 + [0.95, 0.95]
        bruit, _seuil, _trop = audio.calibrer(mesures)
        self.assertLess(bruit, 0.2)

    def test_trop_bruyant(self):
        _b, _s, trop = audio.calibrer([0.60] * 30)
        self.assertTrue(trop)

    def test_vide(self):
        with self.assertRaises(ValueError):
            audio.calibrer([])


if __name__ == "__main__":
    unittest.main()

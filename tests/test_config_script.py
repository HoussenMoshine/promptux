"""Tests du script, de la configuration et de la persistance."""
from __future__ import annotations

import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import config  # noqa: E402
import script as script_mod  # noqa: E402


class TestScript(unittest.TestCase):
    def test_types_de_lignes(self):
        lignes = script_mod.decouper("# Titre\ncorps\n\n## Sous-titre\nsuite")
        self.assertEqual(lignes[0]["type"], "titre")
        self.assertEqual(lignes[0]["texte"], "Titre")
        self.assertEqual(lignes[1]["type"], "corps")
        self.assertEqual(lignes[2]["type"], "vide")
        self.assertEqual(lignes[3]["niveau"], 2)
        self.assertEqual(lignes[4]["texte"], "suite")

    def test_diese_sans_espace_reste_du_corps(self):
        lignes = script_mod.decouper("#pasunetitre")
        self.assertEqual(lignes[0]["type"], "corps")

    def test_listes(self):
        lignes = script_mod.decouper("- premier\n* deuxième\n• troisième")
        self.assertEqual([l["type"] for l in lignes], ["liste"] * 3)
        self.assertEqual([l["texte"] for l in lignes],
                         ["premier", "deuxième", "troisième"])

    def test_citation(self):
        lignes = script_mod.decouper("> une citation")
        self.assertEqual(lignes[0]["type"], "citation")
        self.assertEqual(lignes[0]["texte"], "une citation")

    def test_sections(self):
        lignes = script_mod.decouper("# Un\nbla\n# Deux\nbla")
        sections = script_mod.sections(lignes)
        self.assertEqual([t for t, _ in sections], ["Un", "Deux"])
        self.assertEqual([i for _, i in sections], [0, 2])

    def test_statistiques(self):
        mots, minutes = script_mod.statistiques("un deux trois quatre")
        self.assertEqual(mots, 4)
        self.assertAlmostEqual(minutes, 4 / 140, places=4)

    def test_statistiques_vide(self):
        self.assertEqual(script_mod.statistiques(""), (0, 0.0))

    def test_texte_vide(self):
        self.assertEqual(script_mod.decouper(""), [])

    def test_aller_retour_fichier(self):
        with tempfile.TemporaryDirectory() as d:
            chemin = pathlib.Path(d) / "essai.md"
            self.assertTrue(script_mod.ecrire(chemin, "# Salut\n\nÇa marche"))
            self.assertEqual(script_mod.lire(chemin), "# Salut\n\nÇa marche")

    def test_caracteres_speciaux(self):
        texte = "a < b & c > d"
        lignes = script_mod.decouper(texte)
        self.assertEqual(lignes[0]["texte"], texte)

    def test_liste_recursive(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            base = pathlib.Path(d)
            (base / "racine.md").write_text("a", encoding="utf-8")
            (base / "sous").mkdir()
            (base / "sous" / "enfant.md").write_text("b", encoding="utf-8")
            (base / "sous" / "autre.txt").write_text("c", encoding="utf-8")
            (base / "image.jpg").write_text("x", encoding="utf-8")
            tous = script_mod.lister(base)
            noms = {p.name for p in tous}
            self.assertEqual(noms, {"racine.md", "enfant.md", "autre.txt"})
            plats = script_mod.lister(base, recursif=False)
            self.assertEqual([p.name for p in plats], ["racine.md"])


class TestDossierScripts(unittest.TestCase):
    def test_defaut_vide(self):
        conf = config.valider({})
        self.assertEqual(conf["dossier_scripts"], "")

    def test_chemin_personnalise(self):
        conf = config.valider({"dossier_scripts": "/tmp/mes scripts"})
        self.assertEqual(conf["dossier_scripts"], "/tmp/mes scripts")

    def test_type_invalide(self):
        conf = config.valider({"dossier_scripts": 42})
        self.assertEqual(conf["dossier_scripts"], "")


class TestConfig(unittest.TestCase):
    def test_valider_vide(self):
        conf = config.valider({})
        for cle, valeur in config.DEFAULTS.items():
            self.assertEqual(conf[cle], valeur)

    def test_valider_borne(self):
        conf = config.valider({"police": 999, "vitesse": -5, "ancre_bas": "abc"})
        self.assertEqual(conf["police"], 64)
        self.assertEqual(conf["vitesse"], 10)
        self.assertEqual(conf["ancre_bas"], config.DEFAULTS["ancre_bas"])

    def test_valider_couleur(self):
        conf = config.valider({"couleur_texte": "rouge"})
        self.assertEqual(conf["couleur_texte"], config.DEFAULTS["couleur_texte"])
        conf = config.valider({"couleur_texte": "#123456"})
        self.assertEqual(conf["couleur_texte"], "#123456")

    def test_valider_choix(self):
        conf = config.valider({"commandes": "parfois"})
        self.assertEqual(conf["commandes"], "survol")

    def test_sauver_et_charger(self):
        with tempfile.TemporaryDirectory() as d:
            chemin = pathlib.Path(d) / "reglages.json"
            conf = config.valider({"police": 34, "voix": False})
            self.assertTrue(config.sauver(conf, chemin))
            relu = config.charger(chemin)
            self.assertEqual(relu["police"], 34)
            self.assertFalse(relu["voix"])

    def test_fichier_corrompu(self):
        with tempfile.TemporaryDirectory() as d:
            chemin = pathlib.Path(d) / "reglages.json"
            chemin.write_text("{ pas du json", encoding="utf-8")
            conf = config.charger(chemin)
            self.assertEqual(conf["police"], config.DEFAULTS["police"])

    def test_ecriture_atomique(self):
        with tempfile.TemporaryDirectory() as d:
            chemin = pathlib.Path(d) / "reglages.json"
            config.sauver(config.valider({}), chemin)
            contenu = json.loads(chemin.read_text(encoding="utf-8"))
            self.assertIn("police", contenu)
            self.assertEqual([p.name for p in pathlib.Path(d).iterdir()], ["reglages.json"])

    def test_migration_depuis_ancien_nom(self):
        with tempfile.TemporaryDirectory() as d:
            ancien = pathlib.Path(d) / "prompteur"
            ancien.mkdir()
            (ancien / "reglages.json").write_text(
                json.dumps({"police": 41, "dossier_scripts": "/tmp/scripts"}),
                encoding="utf-8")
            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": d}):
                self.assertEqual(config.config_dir().name, "promptux")
                conf = config.charger()
            self.assertEqual(conf["police"], 41)
            self.assertEqual(conf["dossier_scripts"], "/tmp/scripts")

    def test_nouveau_fichier_prioritaire(self):
        with tempfile.TemporaryDirectory() as d:
            for nom, police in (("prompteur", 41), ("promptux", 22)):
                dossier = pathlib.Path(d) / nom
                dossier.mkdir()
                (dossier / "reglages.json").write_text(
                    json.dumps({"police": police}), encoding="utf-8")
            with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": d}):
                conf = config.charger()
            self.assertEqual(conf["police"], 22)


class TestGeometrieMemorisee(unittest.TestCase):
    def test_defaut(self):
        conf = config.valider({})
        r = config.geometrie_pour(conf, [0, 0, 1280, 680])
        self.assertEqual(r[1] + r[3], 680)
        self.assertAlmostEqual(r[0] + r[2] / 2, 640, delta=1)

    def test_memorisation(self):
        conf = config.valider({})
        zone = [0, 0, 1280, 680]
        config.memoriser_geometrie(conf, zone, [100, 400, 800, 280])
        self.assertEqual(config.geometrie_pour(conf, zone), [100, 400, 800, 280])

    def test_autre_resolution(self):
        conf = config.valider({})
        config.memoriser_geometrie(conf, [0, 0, 1280, 680], [100, 400, 800, 280])
        r = config.geometrie_pour(conf, [0, 0, 1024, 600])
        self.assertEqual(r[1] + r[3], 600)

    def test_geometrie_hors_ecran(self):
        conf = config.valider({"geometrie": {"1280x680": [5000, 5000, 900, 250]}})
        r = config.geometrie_pour(conf, [0, 0, 1280, 680])
        self.assertLessEqual(r[0] + r[2], 1280)
        self.assertLessEqual(r[1] + r[3], 680)


if __name__ == "__main__":
    unittest.main()

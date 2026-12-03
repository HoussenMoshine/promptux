"""Tests des opérations de l'explorateur et du bornage du défilement."""
from __future__ import annotations

import pathlib
import sys
import tempfile
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import config  # noqa: E402
import editeur  # noqa: E402
import geometrie  # noqa: E402
import script as script_mod  # noqa: E402


class TestOperationsFichiers(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = pathlib.Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_lister_enfants_trie_et_filtre(self):
        (self.base / "b.md").write_text("b", encoding="utf-8")
        (self.base / "a.txt").write_text("a", encoding="utf-8")
        (self.base / "image.png").write_text("x", encoding="utf-8")
        (self.base / "Zdossier").mkdir()
        (self.base / "Adossier").mkdir()
        (self.base / ".cache").mkdir()
        dossiers, fichiers = script_mod.lister_enfants(self.base)
        self.assertEqual([d.name for d in dossiers], ["Adossier", "Zdossier"])
        self.assertEqual([f.name for f in fichiers], ["a.txt", "b.md"])

    def test_sous(self):
        self.assertTrue(script_mod.sous(self.base, self.base / "sous" / "x.md"))
        self.assertFalse(script_mod.sous(self.base, self.base))
        self.assertFalse(script_mod.sous(self.base, self.base.parent / "autre"))

    def test_creer_script_et_nom_unique(self):
        premier = script_mod.creer_script(self.base, "mon script")
        self.assertEqual(premier.name, "mon script.md")
        self.assertEqual(premier.read_text(encoding="utf-8"), "# Nouveau script\n\n")
        second = script_mod.creer_script(self.base, "mon script")
        self.assertEqual(second.name, "mon script-2.md")

    def test_creer_dossier(self):
        dossier = script_mod.creer_dossier(self.base, "nouveau")
        self.assertTrue(dossier.is_dir())
        self.assertIsNone(script_mod.creer_dossier(self.base, "nouveau"))
        self.assertIsNone(script_mod.creer_dossier(self.base, "../dehors"))

    def test_renommer(self):
        chemin = script_mod.creer_script(self.base, "avant")
        renomme = script_mod.renommer(chemin, "après.md")
        self.assertEqual(renomme.name, "après.md")
        self.assertFalse(chemin.exists())
        self.assertIsNone(script_mod.renommer(renomme, "../dehors.md"))

    def test_renommer_collision(self):
        a = script_mod.creer_script(self.base, "a")
        script_mod.creer_script(self.base, "b")
        self.assertIsNone(script_mod.renommer(a, "b.md"))
        self.assertTrue(a.exists())

    def test_dupliquer(self):
        original = script_mod.creer_script(self.base, "script")
        copie = script_mod.dupliquer(original)
        self.assertEqual(copie.name, "script-copie.md")
        self.assertEqual(copie.read_text(encoding="utf-8"),
                         original.read_text(encoding="utf-8"))
        self.assertEqual(script_mod.dupliquer(original).name, "script-copie-2.md")

    def test_supprimer_dossier_recursif(self):
        dossier = script_mod.creer_dossier(self.base, "dossier")
        (dossier / "a.md").write_text("a", encoding="utf-8")
        (dossier / "sous").mkdir()
        (dossier / "sous" / "b.md").write_text("b", encoding="utf-8")
        self.assertEqual(script_mod.compter(dossier), 2)
        self.assertTrue(script_mod.supprimer(dossier))
        self.assertFalse(dossier.exists())

    def test_lister_enfants_avec_masques(self):
        (self.base / "Visible").mkdir()
        (self.base / "Cache").mkdir()
        (self.base / "Cache" / "a.md").write_text("a", encoding="utf-8")
        dossiers, _fichiers = script_mod.lister_enfants(self.base, [self.base / "Cache"])
        self.assertEqual([d.name for d in dossiers], ["Visible"])
        self.assertTrue((self.base / "Cache" / "a.md").exists())

    def test_masquer_un_fichier_ne_le_supprime_pas(self):
        (self.base / "Cache.md").write_text("contenu", encoding="utf-8")
        (self.base / "Garde.md").write_text("contenu", encoding="utf-8")
        _dossiers, fichiers = script_mod.lister_enfants(
            self.base, [self.base / "Cache.md"])
        self.assertEqual([f.name for f in fichiers], ["Garde.md"])
        self.assertTrue((self.base / "Cache.md").exists())

    def test_est_masque(self):
        self.assertTrue(script_mod.est_masque(self.base / "Cache", [self.base / "Cache"]))
        self.assertFalse(script_mod.est_masque(self.base / "Autre", [self.base / "Cache"]))

    def test_nettoyer_masques(self):
        dedans = str(self.base / "Cache")
        dehors = str(self.base.parent / "autre")
        self.assertEqual(script_mod.nettoyer_masques([dedans, dehors], self.base), [dedans])

    def test_config_masques(self):
        conf = config.valider({"dossiers_masques": ["/tmp/un", 5, None],
                               "fichiers_masques": ["/tmp/deux.md", "invalide"]})
        self.assertEqual(conf["dossiers_masques"], ["/tmp/un"])
        self.assertEqual(conf["fichiers_masques"], ["/tmp/deux.md", "invalide"])

    def test_masques_valides_ecarte_les_cibles_disparues(self):
        garde = script_mod.creer_dossier(self.base, "En cours")
        fichier = script_mod.creer_script(self.base, "garde")
        disparu = str(self.base / "supprime.md")
        dehors = str(self.base.parent / "ailleurs")
        self.assertEqual(
            script_mod.masques_valides([str(garde), str(fichier), disparu, dehors], self.base),
            [str(garde), str(fichier)])

    def test_masques_valides_supporte_les_entrees_invalides(self):
        self.assertEqual(script_mod.masques_valides(None, self.base), [])
        self.assertEqual(script_mod.masques_valides([5, "", object()], self.base), [])

    def test_nom_propre(self):
        self.assertEqual(script_mod._propre(" ../../truc "), "truc")


class TestActionsExplorateur(unittest.TestCase):
    """Cible, confirmation, restauration et clavier, sans fenêtre ni affichage."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = pathlib.Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_cible_indefinie_sans_selection(self):
        self.assertIsNone(editeur.cible_action(None, self.base))
        self.assertIsNone(editeur.cible_action(self.base, self.base))
        self.assertIsNone(editeur.preparer_action("supprimer", None, self.base))
        self.assertIsNone(editeur.preparer_action("renommer", None, self.base))

    def test_cible_hors_dossier_refusee(self):
        dehors = self.base.parent / "dehors.md"
        self.assertIsNone(editeur.cible_action(dehors, self.base))
        self.assertIsNone(editeur.preparer_action("supprimer", dehors, self.base))

    def test_preparation_suppression_nomme_la_cible(self):
        script = script_mod.creer_script(self.base, "a-supprimer")
        preparation = editeur.preparer_action("supprimer", script, self.base)
        self.assertEqual(preparation["cible"], script)
        self.assertIn("a-supprimer.md", preparation["confirmation"]["titre"])
        self.assertEqual(preparation["confirmation"]["bouton"], "Supprimer")

        dossier = script_mod.creer_dossier(self.base, "dossier")
        (dossier / "x.md").write_text("x", encoding="utf-8")
        preparation = editeur.preparer_action("supprimer", dossier, self.base)
        self.assertIn("1 script(s)", preparation["confirmation"]["detail"])

    def test_rafraichissement_conserve_ou_vide_la_selection(self):
        script = script_mod.creer_script(self.base, "garder")
        self.assertEqual(editeur.selection_rafraichie(script), str(script))
        self.assertEqual(editeur.selection_rafraichie(None), editeur.SELECTION_VIDE)
        self.assertEqual(editeur.selection_restaurable(str(script), {str(script)}),
                         str(script))
        self.assertIsNone(editeur.selection_restaurable(str(script), set()))
        self.assertIsNone(editeur.selection_restaurable("", {str(script)}))

    def test_touches_explorateur(self):
        attendu = {
            ("F2", False, False): "_action_renommer",
            ("Delete", False, False): "_action_supprimer",
            ("d", True, False): "_action_dupliquer",
            ("D", True, False): "_action_dupliquer",
            ("n", True, True): "_nouveau_dossier",
            ("N", True, True): "_nouveau_dossier",
            ("n", True, False): "_nouveau",
        }
        for (nom, controle, maj), action in attendu.items():
            with self.subTest(touche=nom, controle=controle, maj=maj):
                self.assertEqual(
                    editeur.action_pour_touche(nom, controle, maj), action)
                self.assertTrue(hasattr(editeur.Editeur, action))
        self.assertIsNone(editeur.action_pour_touche("d", True, True))
        self.assertIsNone(editeur.action_pour_touche("F2", False, True))


class TestDefilement(unittest.TestCase):
    def test_borner_offset(self):
        self.assertEqual(geometrie.borner_offset(-5, 100), 0.0)
        self.assertEqual(geometrie.borner_offset(150, 100), 100.0)
        self.assertEqual(geometrie.borner_offset(20, 0), 0.0)

    def test_ligne_courante(self):
        blocs = [{"y": 0, "h": 40}, {"y": 50, "h": 40}, {"y": 100, "h": 40}]
        self.assertEqual(geometrie.ligne_courante(blocs, 0), 0)
        self.assertEqual(geometrie.ligne_courante(blocs, 60), 1)
        self.assertEqual(geometrie.ligne_courante(blocs, 120), 2)
        self.assertEqual(geometrie.ligne_courante([], 0), 0)


class TestSurveillanceEtAide(unittest.TestCase):
    """Décisions pures du suivi de disque et de la taille de l'aide."""

    def test_evenements_structurels_seulement(self):
        for nick in ("created", "deleted", "moved", "renamed",
                     "moved-in", "moved-out", "MOVED-IN"):
            with self.subTest(nick=nick):
                self.assertTrue(editeur.evenement_structurel(nick))
        for nick in ("changed", "changes-done-hint", "attribute-changed",
                     "pre-unmount", "unmounted", "", None, "autre"):
            with self.subTest(nick=nick):
                self.assertFalse(editeur.evenement_structurel(nick))

    def test_aide_tient_dans_l_ecran(self):
        for largeur, hauteur in ((1280, 720), (1280, 680), (1024, 600), (800, 480)):
            with self.subTest(ecran=(largeur, hauteur)):
                l, h = editeur.taille_fenetre_aide(largeur, hauteur)
                self.assertLess(l, largeur)
                self.assertLessEqual(h, hauteur)
                self.assertGreaterEqual(l, 320)
                self.assertGreaterEqual(h, 260)

    def test_aide_pas_plus_grande_que_limite(self):
        self.assertEqual(editeur.taille_fenetre_aide(3840, 2160),
                         (editeur.AIDE_LARGEUR_MAX, editeur.AIDE_HAUTEUR_MAX))
        self.assertLessEqual(len(editeur.AIDE.splitlines()), 60)


if __name__ == "__main__":
    unittest.main()

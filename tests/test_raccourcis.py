"""Concordance entre les touches réellement traitées et l'aide affichée.

Aucun widget n'est créé : on inspecte les tables de correspondance des deux
modules. Une touche documentée doit être traitée, et une touche traitée doit
être documentée, dans la même portée (bandeau ou éditeur).
"""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import bandeau  # noqa: E402
import editeur  # noqa: E402

PORTEE_BANDEAU = "bandeau"
PORTEE_EDITEUR = "éditeur"


def documentees(portee: str) -> set:
    """Signatures annoncées dans l'aide pour une portée."""
    return {cle for entree in editeur.RACCOURCIS if entree.portee == portee
            for cle in entree.cles}


def traitees(portee: str) -> set:
    """Signatures lues par le dispatch réel de la portée."""
    if portee == PORTEE_BANDEAU:
        return (set(bandeau.TOUCHES_BANDEAU_CTRL)
                | set(bandeau.TOUCHES_BANDEAU)
                | set(bandeau.GESTES_BANDEAU))
    return (set(editeur.TOUCHES_EDITEUR)
            | set(editeur.TOUCHES_RECHERCHE)
            | set(editeur.GESTES_EDITEUR))


class TestTableRaccourcis(unittest.TestCase):
    def test_portees_et_descriptions_non_vides(self):
        for entree in editeur.RACCOURCIS:
            with self.subTest(touche=entree.touche):
                self.assertIsInstance(entree, editeur.Raccourci)
                self.assertIn(entree.portee, (PORTEE_BANDEAU, PORTEE_EDITEUR))
                self.assertTrue(entree.touche.strip())
                self.assertTrue(entree.description.strip())
                self.assertTrue(entree.cles)
                self.assertTrue(entree.section.strip())

    def test_touche_documentee_est_traite(self):
        for entree in editeur.RACCOURCIS:
            for cle in entree.cles:
                with self.subTest(portee=entree.portee, touche=entree.touche, cle=cle):
                    self.assertIn(cle, traitees(entree.portee))

    def test_aucune_touche_traitee_non_documentee(self):
        for portee in (PORTEE_BANDEAU, PORTEE_EDITEUR):
            pour = traitees(portee) - documentees(portee)
            self.assertEqual(pour, set(),
                             f"touches actives non documentées ({portee}) : {pour}")

    def test_aide_generee_depuis_la_table(self):
        self.assertEqual(editeur.AIDE, editeur.generer_aide())
        for entree in editeur.RACCOURCIS:
            with self.subTest(touche=entree.touche):
                self.assertIn(entree.touche, editeur.AIDE)
                self.assertIn(entree.description, editeur.AIDE)
        self.assertLessEqual(len(editeur.AIDE.splitlines()), 60)

    def test_callbacks_des_tables_sont_reels(self):
        tables = (editeur.TOUCHES_EDITEUR, editeur.TOUCHES_RECHERCHE)
        for table in tables:
            for cle, callback in table.items():
                with self.subTest(cle=cle, callback=callback):
                    self.assertTrue(callable(getattr(editeur.Editeur, callback, None)))

    def test_dispatch_editeur_reste_fidele(self):
        attendu = {
            ("n", True, False): "_nouveau",
            ("d", True, False): "_action_dupliquer",
            ("n", True, True): "_nouveau_dossier",
            ("F2", False, False): "_action_renommer",
            ("Delete", False, False): "_action_supprimer",
        }
        for cle, action in attendu.items():
            with self.subTest(cle=cle):
                self.assertEqual(editeur.action_pour_touche(*cle), action)
        self.assertIsNone(editeur.action_pour_touche("Escape"))
        self.assertIsNone(editeur.action_pour_touche("f", False, True))

    def test_ajouts_recents_sont_documentes(self):
        textes = [(e.portee, e.touche, e.description) for e in editeur.RACCOURCIS]
        for portee, touche, morceau in (
            (PORTEE_BANDEAU, "H", "overlays"),
            (PORTEE_BANDEAU, "Ctrl L", "témoin persistant"),
            (PORTEE_BANDEAU, "Échap", "fermer le bandeau"),
            (PORTEE_BANDEAU, "Ctrl + molette", "Maj"),
            (PORTEE_EDITEUR, "F2", "renommer"),
            (PORTEE_EDITEUR, "Suppr", "supprimer"),
            (PORTEE_EDITEUR, "Ctrl D", "dupliquer"),
            (PORTEE_EDITEUR, "Ctrl Maj N", "nouveau dossier"),
            (PORTEE_EDITEUR, "Entrée / Maj+Entrée", "précédent"),
            (PORTEE_EDITEUR, "Échap", "recherche"),
            (PORTEE_EDITEUR, "Ctrl + molette", "police"),
        ):
            with self.subTest(portee=portee, touche=touche):
                self.assertIn((portee, touche), {
                    (p, t) for p, t, d in textes if morceau in d})


if __name__ == "__main__":
    unittest.main()

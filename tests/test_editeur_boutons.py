"""Contrat des boutons de l'éditeur, vérifiable sans affichage.

Aucun widget n'est créé ici : on importe seulement le module et on contrôle
la table qui pilote l'interface (callback, icône, libellé, précondition).
"""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import editeur  # noqa: E402

# Liste blanche indépendante : noms d'icônes présents dans Adwaita/Mint.
ICONES_SURES = frozenset({
    "document-new-symbolic", "document-open-symbolic", "document-save-symbolic",
    "media-playback-start-symbolic", "emblem-system-symbolic",
    "help-browser-symbolic", "view-restore-symbolic", "folder-new-symbolic",
    "document-edit-symbolic", "edit-copy-symbolic", "edit-delete-symbolic",
    "view-reveal-symbolic", "view-refresh-symbolic", "dialog-information",
})


class TestTableBoutons(unittest.TestCase):
    def test_effectif_et_cles_uniques(self):
        self.assertEqual(len(editeur.BOUTONS), 14)
        clefs = [b.cle for b in editeur.BOUTONS]
        self.assertEqual(len(clefs), len(set(clefs)))
        self.assertEqual(sum(b.zone == "entete" for b in editeur.BOUTONS), 7)
        self.assertEqual(sum(b.zone == "outils" for b in editeur.BOUTONS), 7)

    def test_chaque_bouton_a_un_callback_reel(self):
        for bouton in editeur.BOUTONS:
            with self.subTest(bouton=bouton.cle):
                self.assertTrue(
                    callable(getattr(editeur.Editeur, bouton.callback, None)),
                    f"callback absent : {bouton.callback}")

    def test_chaque_bouton_a_une_icone_non_vide(self):
        for bouton in editeur.BOUTONS:
            with self.subTest(bouton=bouton.cle):
                self.assertIsInstance(bouton.icone, str)
                self.assertTrue(bouton.icone.strip())

    def test_icones_dans_la_liste_blanche(self):
        for bouton in editeur.BOUTONS:
            with self.subTest(bouton=bouton.cle):
                self.assertIn(bouton.icone, editeur.ICONES_AUTORISEES)
                self.assertIn(bouton.icone, ICONES_SURES)

    def test_icone_de_rechange_autorisee(self):
        self.assertIn(editeur.ICONE_FALLBACK, editeur.ICONES_AUTORISEES)
        self.assertIn(editeur.ICONE_FALLBACK, ICONES_SURES)
        self.assertEqual(editeur._icone_disponible(""), False)

    def test_libelle_court_pour_aucun_bouton_vide(self):
        for bouton in editeur.BOUTONS:
            with self.subTest(bouton=bouton.cle):
                self.assertTrue(bouton.libelle.strip())
                self.assertTrue(bouton.infobulle.strip())

    def test_preconditions_connues(self):
        for bouton in editeur.BOUTONS:
            with self.subTest(bouton=bouton.cle):
                self.assertIn(bouton.precondition, editeur.PRECONDITIONS)

    def test_actions_sans_effet_sont_desactivees(self):
        table = {b.cle: b for b in editeur.BOUTONS}
        self.assertEqual(table["renommer"].precondition, "selection")
        self.assertEqual(table["dupliquer"].precondition, "fichier")
        self.assertEqual(table["supprimer"].precondition, "selection")
        # « Bandeau » reste toujours cliquable : sans bandeau, il le lance.
        self.assertIsNone(table["basculer"].precondition)


if __name__ == "__main__":
    unittest.main()

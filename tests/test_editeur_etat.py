"""État de l'éditeur : comptage, durée, modification et bouclage.

Fonctions pures uniquement : aucun widget n'est créé, aucun fichier n'est
écrit, ces tests tournent sans affichage.
"""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src"))

import editeur  # noqa: E402
import script as script_mod  # noqa: E402


class TestComptageMots(unittest.TestCase):
    def test_texte_vide(self):
        self.assertEqual(editeur.compter_mots(""), 0)
        self.assertEqual(editeur.compter_mots("   \n\t  "), 0)

    def test_separateurs_divers(self):
        self.assertEqual(editeur.compter_mots("un  deux\ntrois\tquatre"), 4)

    def test_ponctuation_et_accents(self):
        self.assertEqual(editeur.compter_mots("Ça va, très bien ! Oui…"), 6)

    def test_coherent_avec_statistiques_du_script(self):
        texte = "# Titre\nPremière ligne.\nDeuxième ligne.\n"
        self.assertEqual(editeur.compter_mots(texte), script_mod.statistiques(texte)[0])


class TestFormatageDuree(unittest.TestCase):
    def test_zero_et_invalide(self):
        self.assertEqual(editeur.formater_duree(0), "0 s")
        self.assertEqual(editeur.formater_duree(-2), "0 s")
        self.assertEqual(editeur.formater_duree("pas un nombre"), "0 s")

    def test_moins_d_une_minute(self):
        self.assertEqual(editeur.formater_duree(0.5), "30 s")
        self.assertEqual(editeur.formater_duree(1 / 60), "1 s")

    def test_minutes_et_secondes(self):
        self.assertEqual(editeur.formater_duree(1), "1 min")
        self.assertEqual(editeur.formater_duree(1.5), "1 min 30 s")
        self.assertEqual(editeur.formater_duree(12.25), "12 min 15 s")


class TestVitesseLecture(unittest.TestCase):
    def test_repli_sans_cle(self):
        self.assertEqual(editeur.vitesse_lecture({}), script_mod.MOTS_PAR_MINUTE)
        self.assertEqual(editeur.vitesse_lecture(None), script_mod.MOTS_PAR_MINUTE)

    def test_cle_configuree(self):
        self.assertEqual(editeur.vitesse_lecture({"mots_par_minute": 100}), 100)
        self.assertEqual(editeur.vitesse_lecture({"vitesse_lecture": 90}), 90)

    def test_valeur_invalide_ou_nulle(self):
        for brut in ({"mots_par_minute": "x"}, {"mots_par_minute": 0},
                     {"mots_par_minute": -5}):
            with self.subTest(brut=brut):
                self.assertEqual(editeur.vitesse_lecture(brut),
                                 script_mod.MOTS_PAR_MINUTE)

    def test_duree_suit_la_vitesse(self):
        texte = " ".join(["mot"] * 140)
        self.assertEqual(editeur.duree_lecture(texte, {}), 1.0)
        self.assertEqual(editeur.duree_lecture(texte, {"mots_par_minute": 70}), 2.0)
        self.assertEqual(editeur.duree_lecture("", {}), 0.0)


class TestEtatModifie(unittest.TestCase):
    def test_tampon_identique(self):
        self.assertFalse(editeur.etat_modifie("", ""))
        self.assertFalse(editeur.etat_modifie("texte\n", "texte\n"))

    def test_tampon_different(self):
        self.assertTrue(editeur.etat_modifie("texte", ""))
        self.assertTrue(editeur.etat_modifie("texte", "texte "))
        self.assertTrue(editeur.etat_modifie("", "texte"))

    def test_retour_a_la_reference(self):
        reference = "ligne un\nligne deux\n"
        self.assertTrue(editeur.etat_modifie(reference + "plus", reference))
        self.assertFalse(editeur.etat_modifie(reference, reference))


class TestBouclageRecherche(unittest.TestCase):
    def test_sans_resultat(self):
        self.assertEqual(editeur.index_resultat(-1, 0, 1), -1)
        self.assertEqual(editeur.index_resultat(2, 0, -1), -1)

    def test_depuis_aucune_selection(self):
        self.assertEqual(editeur.index_resultat(-1, 4, 1), 0)
        self.assertEqual(editeur.index_resultat(-1, 4, -1), 3)

    def test_bouclage_aux_extremites(self):
        self.assertEqual(editeur.index_resultat(3, 4, 1), 0)
        self.assertEqual(editeur.index_resultat(0, 4, -1), 3)
        self.assertEqual(editeur.index_resultat(1, 4, 1), 2)

    def test_resultat_unique(self):
        self.assertEqual(editeur.index_resultat(0, 1, 1), 0)
        self.assertEqual(editeur.index_resultat(0, 1, -1), 0)

    def test_parcours_complet(self):
        index = -1
        vus = []
        for _ in range(6):
            index = editeur.index_resultat(index, 3, 1)
            vus.append(index)
        self.assertEqual(vus, [0, 1, 2, 0, 1, 2])


class TestTaillePolice(unittest.TestCase):
    def test_repli_13px(self):
        self.assertEqual(editeur.taille_police_editeur({}), 13)
        self.assertEqual(editeur.taille_police_editeur(None), 13)
        self.assertEqual(editeur.taille_police_editeur({"police_editeur": "x"}), 13)

    def test_valeur_configuree_bornee(self):
        self.assertEqual(editeur.taille_police_editeur({"police_editeur": 18}), 18)
        self.assertEqual(editeur.taille_police_editeur({"police_editeur": 2}), 8)
        self.assertEqual(editeur.taille_police_editeur({"police_editeur": 99}), 32)


if __name__ == "__main__":
    unittest.main()

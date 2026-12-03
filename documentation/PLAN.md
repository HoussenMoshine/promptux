# PLAN — polissage éditeur / explorateur

## État vérifié (reprise)
- `python3 -m unittest discover -s tests` → 88 tests, 88 verts (vérifié en session).
- Aucun test n'écrit dans `~/.config/promptux/`.
- Handoff cohérent avec le dépôt ; le « prochain pas » n°1 est du polissage à arbitrer avec l'utilisateur.

## Demande utilisateur
« Des boutons tout en haut de l'éditeur semblent ne rien faire : les tester, les corriger.
Puis polir l'éditeur, et améliorer l'explorateur de fichiers si nécessaire. »

## Incréments
1. **[fait]** Boutons muets — table `BOUTONS` (14 entrées) pilotant l'interface, repli d'icône
   via `Gtk.IconTheme`, sensibilité liée à la sélection, messages d'état. 5 retours muets
   corrigés (« Basculer » sans bandeau, échec d'enregistrement, « Actualiser », « Nouveau
   script » sans dossier, actions destructrices cliquables sans sélection).
   Tests : `tests/test_editeur_boutons.py`. Vérif : 96 tests verts.
2. **[fait]** Boutons muets — table `BOUTONS` (14 entrées) pilotant l'interface, repli d'icône
   via `Gtk.IconTheme`, sensibilité liée à la sélection, messages d'état. 5 retours muets
   corrigés (« Basculer » sans bandeau, échec d'enregistrement, « Actualiser », « Nouveau
   script » sans dossier, actions destructrices cliquables sans sélection).
   Tests : `tests/test_editeur_boutons.py`. Vérif : 96 tests verts.
3. **[fait]** Explorateur — déselection avant le menu de zone vide (4 actions, aucune
   destructrice), F2/Suppr/Ctrl+D/Ctrl+Maj+N, actualisation qui restaure la ligne choisie.
   Fonctions pures `cible_action`, `preparer_action`, `selection_rafraichie`,
   `selection_restaurable`, `action_pour_touche`. Vérif : 101 tests verts.
4. **[fait]** Bandeau — `image_propre()`, `afficher_overlays()`, raccourci `H` qui masque
   tous les HUD ; verrou qui laisse ✕ et l'éditeur cliquables avec témoin persistant ; ligne
   enregistrée à chaque pause et restaurée sans compte à rebours (`compte_au_demarrage`).
   `config.borner_ligne()`, `ligne_pour()`, `positions_avec_ligne()`. Vérif : 113 tests verts.
   Reste dû : `H` et le verrou ne sont pas encore documentés dans l'aide intégrée
   (`AIDE` de `src/editeur.py`), seulement dans `README.md`.
5. **[fait]** Lisibilité et garde-fous éditeur — titre `*` et confirmation Enregistrer /
   Abandonner / Annuler, compteur de recherche `n/total` + Échap, barre d'état mots/durée/
   ligne, police 13 px ajustable Ctrl+molette (session seulement). Vérif : 134 tests verts.
6. **[fait]** Aide et cohérence des raccourcis — table `RACCOURCIS` générant `AIDE`, dispatchs
   lus depuis des tables (documenté ↔ traité, testé dans les deux sens), smoke test Xvfb.
   Touches révélées : `H`, `Échap` du bandeau, `Ctrl+Maj+molette`, gestes en mode verrouillé.
   Vérif : 141 tests verts.
7. **[en cours]** Bandeau, fiabilité d'affichage — témoin micro honnête (capture réellement
   testée), reflow ancré sur la ligne pendant le redimensionnement, presets de largeur.
8. **[fait]** Explorateur, quatre bugs signalés en usage réel — (a) masquer cache vraiment
   (`_masques_effectifs` supprimée : plus d'exception pour le script ouvert, plus de mention
   `(masqué)`) et les masques orphelins sont purgés (`script_mod.masques_valides`) ;
   (b) suivi du disque par `Gio.FileMonitor` sur chaque dossier affiché, reconstruction
   différée 400 ms et gardée par comparaison de chemins (les écritures de contenu ne font pas
   sauter la liste) ; (c) bouton « Bandeau » toujours sensible : sans bandeau il le lance ;
   (d) aide dans une fenêtre défilante bornée à 85 % × 80 % de l'écran utile
   (`taille_fenetre_aide`, `zone_utile`). Vérif : 146 tests verts + smoke Xvfb 1280 × 720.

9. **[fait]** Publication — renommage « Prompteur » → « Promptux » (lanceur, `.desktop`,
   titres, aide, chemins), migration transparente des réglages depuis `~/.config/prompteur`,
   logo et captures dans `img/`, README réécrit, `LICENSE` MIT, `.gitignore`.
   Vérif : 148 tests verts.
10. **[fait]** Réglages — deux tests de migration (ancien fichier relu, nouveau prioritaire),
    soit 148 tests verts au total.

## Numérotation de reprise
« Incrément 1 » dans les messages précédents = « boutons muets » ci-dessus (n°2).

## Points hors périmètre pour l'instant
- Menu contextuel du bandeau, overlay de sections, presets de largeur.

## Préparation GitHub
**[fait]** README réécrit, `LICENSE` MIT, `.gitignore`, `Exec=` portable du `.desktop`.
Reste : `git init`, premier commit, dépôt distant.

## Vérif unique
`python3 -m unittest discover -s tests` (depuis la racine du dépôt)

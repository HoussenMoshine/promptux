# Planification — Prompteur léger

**Date d'évaluation :** 29 novembre 2026
**Machine cible :** Linux Mint 21.3, i3-3240, 7,7 Go de RAM, écran 1280×720, X11/Cinnamon

> Ce dossier contient d'abord l'évaluation et la planification (`01` à `10`), puis le code (`src/`, `prompteur`).
> Le **guide d'utilisation** est dans `README.md`.

---

## En une page

### Ce que tu voulais

1. Le texte défile **seulement quand tu parles**, et s'arrête quand tu te tais.
2. Un **bandeau rectangulaire** assez grand, posé **au-dessus de la webcam** (en bas de l'écran).
3. Un **redimensionnement facile** — ton prompteur HTML imposait le plein écran.
4. Quelque chose de **très léger** sur une machine de 2012 à 1280×720.

### Les cinq constats qui ont décidé du projet

| # | Constat | Conséquence |
|---|---|---|
| 1 | Mirada ne place son bandeau **qu'en haut** (`geometry.py`) | Inutilisable tel quel avec une webcam en bas |
| 2 | En mode notch, Mirada **masque la poignée de redimensionnement** | Exactement ton problème actuel |
| 3 | Mirada dépend de **PySide6 : 81 Mo à télécharger** (mesuré) | Contraire à ta contrainte de données |
| 4 | Ta machine a **déjà tout** : PyQt5, GTK3, tkinter, PortAudio | Zéro téléchargement possible |
| 5 | La détection de voix par énergie coûte **0,14 % d'un cœur** (mesuré) | Pas de reconnaissance vocale nécessaire |

### La recommandation retenue

> Python + GTK3 (PyGObject), ~700 lignes, zéro dépendance à installer, ~44 Mo de RAM.
> On reprend de Mirada (MIT, attribution dans le code) la formule du suivi vocal uniquement.

### Décisions prises

| Question | Décision |
|---|---|
| Boîte à outils | **GTK3 / PyGObject** |
| Panneau Cinnamon | **Non déplacé** : le bandeau s'ancre au-dessus et se déplace / redimensionne librement |
| Ancre de lecture | **160 px** du bord bas, distance fixe, réglable |
| Contrôle manuel | **Boutons sur le bandeau** + raccourcis clavier |
| Enregistrement | **Capture du périphérique vidéo dans OBS**, jamais la capture d'écran |

### État d'avancement

Les phases 0 à 6 sont **implémentées et testées** :

- `src/` : 8 modules (`config`, `script`, `audio`, `geometrie`, `rendu`, `bandeau`, `editeur`, `main`) ;
- `prompteur` (lanceur), `prompteur.desktop` (menu Cinnamon), `README.md` (utilisation) ;
- **72 tests unitaires**, tous verts : `python3 -m unittest discover -s tests` ;
- vérifications sur la machine : bandeau à `896×244+192+436` au-dessus du panneau, rendu du texte, barre de commandes, éditeur, réglages, dialogue de calibration, micro PulseAudio actif, suivi vocal simulé (0 px en silence, +55 px en 1 s de parole, arrêt au silence).

### Écarts assumés par rapport au plan initial

1. Le redimensionnement **n'utilise pas `begin_resize_drag`** : il est géré directement (8 zones de bord). Cela garantit les règles voulues sans dépendre de Muffin.
2. La calibration mesure **3 s de silence puis 3 s de parole** et propose une marge en dB.
3. La dernière ligne lue est enregistrée mais **pas réappliquée automatiquement** au démarrage.
4. Le guide OBS est séparé (`10`) : X11 n'exclut pas une fenêtre d'une capture d'écran.
5. Les boutons de la fenêtre principale reçoivent le bouton en argument du signal GTK `clicked` : les callbacks concernés acceptent tous un paramètre optionnel. L'interprétation Markdown a été étendue (listes, citations, gras/italique en ligne, accents).
6. Suite à ta demande : le bandeau a des boutons **fixes** (éditeur, ✕) toujours visibles, une poignée de redimensionnement visible et un bouton de cycle de taille ; l'éditeur **reste ouvert** et deux raccourcis (`Ctrl+P`, `Ctrl+E`) permettent de basculer ; la colonne de gauche est devenue un petit explorateur de fichiers (choix du dossier, sous-dossiers, actualisation).

---

## Documents

| Fichier | Contenu |
|---|---|
| `README.md` | Guide d'utilisation du logiciel |
| `PLANIFICATION.md` | Cette synthèse |
| `01-evaluation-mirada.md` | Audit du projet GitHub |
| `02-audit-machine.md` | Matériel mesuré, écran, panneau, audio |
| `03-audit-prompteur-actuel.md` | Revue du HTML existant |
| `04-choix-technique.md` | Comparaison mesurée des options |
| `05-architecture.md` | Modules, flux, machine à états |
| `06-ux-1280x720.md` | Géométrie, ancre, redimensionnement |
| `07-audio-suivi-voix.md` | Spécification du suivi vocal |
| `08-plan-implementation.md` | Phases, tests, risques |
| `09-annexe-mesures.md` | Protocole et résultats bruts |
| `10-enregistrement-obs.md` | Pourquoi le bandeau n'apparaît pas dans la vidéo |

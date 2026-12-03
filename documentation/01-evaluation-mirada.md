# 01 — Évaluation de Mirada (github.com/jleiva831/mirada)

## 1. Fiche du projet

| Élément | Valeur (relevée le 29/11/2026) |
|---|---|
| Dépôt créé | 26 novembre 2026 |
| Dernier commit | 27 novembre 2026 (`Merge pull request #2`) |
| Commits | 19 |
| Étoiles / forks | 52 / 6 |
| Issues ouvertes | 0 |
| Versions publiées | v0.3.0, v0.4.0, v0.4.1 (toutes le 26/11/2026) |
| Licence | MIT |
| Langage | Python 3.10+, PySide6 (Qt 6) |
| Code source | 1 450 lignes (`src/mirada`) + 401 lignes de tests |
| Poids du dépôt | 2,3 Mo |

Le projet a **deux jours**. Ton impression de « one-shot très alpha » est donc juste sur l'âge, mais pas sur la qualité : le code est mieux structuré que la moyenne des projets d'une semaine, avec tests, CI, packaging `.deb` et AppImage.

## 2. Architecture réelle

| Module | Lignes | Rôle |
|---|---|---|
| `app.py` | 247 | Fenêtre principale (éditeur de script), menu, raccourcis, autosave, point d'entrée |
| `prompter.py` | 471 | Fenêtre du prompteur : rendu `QTextDocument`, mode notch/flottant, événements clavier, dessin |
| `settings.py` | 248 | Boîte de réglages (mode, écran, position caméra, panneau, taille, couleur, voix, calibration, remote) |
| `config.py` | 144 | Persistance JSON validée, script autosauvegardé, parsing des sections `#` |
| `remote.py` | 140 | Serveur HTTP local pour piloter depuis un téléphone (désactivé par défaut) |
| `audio.py` | 135 | Détection de voix par RMS (PortAudio via `sounddevice`) |
| `geometry.py` | 59 | Calcul du rectangle du notch, sans Qt (testable) |

**Bonne idée à retenir :** `geometry.py` ne dépend pas de Qt. C'est exactement le bon découpage — la géométrie se teste sans interface.

## 3. Ce que Mirada fait bien

- **Le concept.** Bandeau collé au bord supérieur, sous la webcam, sans décor, toujours au-dessus des autres fenêtres. C'est la bonne réponse au problème du regard qui va et vient.
- **Le suivi vocal est minimaliste et efficace.** Aucune reconnaissance de mots, aucun modèle : RMS du signal, mise à l'échelle en dBFS, seuil, maintien de 450 ms. C'est ce qui le rend léger.
- **La calibration automatique.** 3 s de silence, percentile 90 des niveaux, marge de 0,12. Simple et robuste (ignore un clic isolé).
- **L'économie de redessins.** 16 ms en défilement, 50 ms à l'arrêt avec micro actif, 250 ms au repos. Détail qu'on retrouve rarement.
- **La géométrie en pourcentage** de la largeur d'écran, donc proportionnée sur n'importe quelle résolution.
- **La robustesse multi-écran** : écran choisi, repli si le moniteur disparaît, réaction aux changements de résolution et de panneau.
- **Le mode XWayland forcé** (`QT_QPA_PLATFORM=xcb`) : lucide, c'est la seule façon de garder « toujours au-dessus » sous Wayland.

## 4. Ce qui ne colle pas avec ton besoin

| Ton besoin | Mirada | Verdict |
|---|---|---|
| Bandeau **au-dessus d'une webcam en bas** | `notch_rect()` place toujours le bandeau en `y = sy + hauteur_du_panneau_haut`, c'est-à-dire **collé en haut** | ❌ Rédhibitoire sans modification |
| Redimensionnement facile | Poignée `QSizeGrip` de **18×18 px**, et **masquée en mode notch** (`self.grip.hide()`) | ❌ Exactement ton problème actuel |
| Déplacement à la souris | Uniquement en mode flottant (`if mode == "floating"`) ; en notch, seulement ←/→ en pourcentage | ❌ |
| Très léger | **81 Mo à télécharger** (PySide6-Essentials 6.12.0), ~90–120 Mo de RAM | ❌ |
| Interface en français | Espagnol, en dur | ⚠️ Gênant mais secondaire |
| Ne pas être capturé par OBS | Aucune option ; un bandeau X11 est capturé en capture d'écran | ⚠️ Contournable (voir 06) |
| Pas de dépendance réseau | Serveur HTTP local, désactivé par défaut | ✅ acceptable |
| Contrôle au clavier | Très complet (espace, ↑↓, sections 1-9, miroir, police) | ✅ à reprendre |

### Le défaut de conception central

Mirada applique la recette du téléprompteur professionnel : **texte qui monte, ligne de lecture en haut du bandeau, lignes à venir en dessous**. C'est correct quand la caméra est en haut de l'écran, ce qui est le cas de 95 % des portables.

Avec une caméra en **bas**, la même recette oblige à mettre le bandeau en haut de l'écran : le regard monte alors de 20 à 30°, et le contact visuel est perdu. Mirada n'a **aucun réglage vertical** : `camera_x_pct` existe, `camera_y_pct` n'existe pas. Le mode flottant permet de poser la fenêtre où on veut, mais il perd le redimensionnement par poignée visible, l'ancrage au panneau et l'alignement automatique — et il n'a pas de logique d'ancre adaptée.

C'est le point qui justifie un développement neuf plutôt qu'un fork : la modification ne serait pas un réglage, mais une **inversion de la logique de lecture**.

## 5. Lecture du suivi vocal

Le cœur tient en 15 lignes (`audio.py`) :

- Blocs de 1 024 échantillons mono `float32` à la fréquence par défaut du périphérique.
- `rms = sqrt(mean(x²))`, converti en niveau 0..1 sur une échelle **−60 dBFS → 0 dBFS**.
- Lissage asymétrique : **attaque immédiate, retombée lente** (0,85 / 0,15).
- Seuil : `0,78 − sensibilité/100 × 0,60`, donc **0,45 à sensibilité 55** (≈ −33 dBFS).
- « Parle » reste vrai **450 ms** après le dernier dépassement (`HOLD_SECONDS`).
- Calibration : percentile 90 du bruit + 0,12 de marge, avec avertissement si le bruit ambiant est trop haut.

Ce qui manque, et qu'on ajoutera :

- Pas de **seuil adaptatif continu** : si le ventilateur s'emballe en cours de prise, le seuil ne suit pas.
- Pas d'**hystérésis** : un seul seuil pour ouvrir et fermer.
- Détection par blocs de 1 024 échantillons à 44,1 kHz, soit **23 ms** — très nerveux, mais le lissage compense.
- Aucune gestion du cas « micro débranché en cours de route » (le flux meurt, `speaking` reste faux, le texte se fige sans message).

## 6. Coût réel sur ta machine

| Poste | Valeur |
|---|---|
| Téléchargement PySide6-Essentials | **81 Mo** (wheel `manylinux_2_34`, compatible glibc 2.35 de Mint 21.3) |
| Installation sur disque | ~200–250 Mo (estimation : Qt6 Core/Gui/Widgets + shiboken + plugins) |
| RAM au repos (fenêtre Qt5 équivalente mesurée) | 71 Mo ; Qt6 légèrement au-dessus, ~90–120 Mo |
| `numpy` + `sounddevice` | déjà installés chez toi, aucun coût |
| `libportaudio2` | déjà installé, aucun coût |

Sur 13 Go libres, le disque n'est pas le problème. Le problème est **81 Mo de données mobiles** pour une fonction que tu peux avoir sans rien télécharger, et ~100 Mo de RAM pris en permanence pendant que tu enregistres.

## 7. Trois façons d'exploiter Mirada

### A. Le forker et le porter sur PyQt5 (2 à 4 h)

PyQt5 5.15.6 est **déjà installé** en paquet système. Le portage est mécanique (imports, `Signal`→`pyqtSignal`, `e.position()`→`e.localPos()`, quelques énumérations). Il faudrait ensuite :

- ajouter un mode « bas » dans `geometry.py` (15 lignes) ;
- réécrire la logique d'ancre pour un bandeau bas (le vrai travail) ;
- réafficher et agrandir la poignée en mode notch ;
- franciser l'interface ;
- retirer ou masquer le contrôle distant.

**Avantages :** base testée, tout de suite fonctionnelle, ~71 Mo de RAM.
**Inconvénients :** PyQt5 est **GPL** — un fork publié devra être GPL (Mirada est MIT, ce serait une régression de licence) ; on hérite de 1 450 lignes dont on n'utilise pas la moitié ; l'interface reste celle de quelqu'un d'autre.
**Quand le choisir :** si tu veux un prompteur qui marche **ce soir** et que la licence ne te concerne pas.

### B. Utiliser Mirada tel quel en mode flottant

Zéro travail, mais la fenêtre flottante n'a pas d'ancrage, pas d'alignement caméra, une poignée de 18 px, et il faut quand même télécharger 81 Mo. **À écarter.**

### C. S'en inspirer et écrire le nôtre (recommandé)

On garde de Mirada : la formule du niveau, le maintien de 450 ms, la calibration par percentile, le principe des redessins adaptatifs, la géométrie en pourcentage, le découpage géométrie/rendu/audio.
On jette : Qt6, le serveur HTTP, le mode flottant générique, l'interface espagnole.
On ajoute : ancre basse réglable, redimensionnement à 8 zones + poignées larges, magnétisme, mode verrou clic-à-travers, calibration continue.

**Coût :** 0 Mo de téléchargement, ~45 Mo de RAM, ~700 lignes. C'est l'objet des documents suivants.

## 8. Verdict

**Mirada est un bon projet, récent, propre, et son idée de suivi vocal est la bonne.** Ce n'est pas une alpha bâclée : c'est un projet de deux jours, bien tenu, avec tests et paquets.

Mais il résout **le problème inverse du tien** : il suppose une caméra en haut. Le corriger n'est pas un réglage, c'est une réécriture de la logique de lecture. Et son socle Qt6 coûte 81 Mo de téléchargement là où ta machine a déjà tout ce qu'il faut.

**Conclusion : s'en inspirer, pas le forker.**

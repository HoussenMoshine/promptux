# 04 — Choix technique

## 1. Les cinq options, mesurées

Toutes les fenêtres de test font 900×300, sans décor, toujours au-dessus, avec du texte.

| Option | RAM mesurée | À télécharger | Redimensionnement | Coins arrondis / alpha | Effort |
|---|---|---|---|---|---|
| Page HTML dans Chromium (`--app`) | **378 Mo** (PSS, 10 processus) | 0 (déjà) | ❌ impossible (pas de cadre de fenêtre, pas de WM) | ✅ | ~0 (existant) |
| **tkinter** | **21 Mo** | 0 | Manuel (zones de bord à coder) | ⚠️ alpha global, coins carrés | ~700 lignes |
| **GTK3 / PyGObject** | **44 Mo** | 0 | ✅ zones de bord + poignées (gérées par le prompteur) | ✅ par pixel | ~700 lignes |
| **PyQt5** | **71 Mo** | 0 | ✅ `startSystemResize` | ✅ | Portage de Mirada + ajouts |
| PySide6 (Mirada) | 90–120 Mo (est.) | **81 Mo** | Partiel (poignée 18 px, masquée en notch) | ✅ | Fork + réécriture de l'ancre |

## 2. Pourquoi le navigateur est éliminé pour l'affichage

Trois raisons, dans l'ordre de gravité :

1. **378 Mo de RAM.** Sur 3,9 Go disponibles, avec OBS qui tourne à côté, c'est le poste le plus lourd du système pour afficher cinq lignes de texte.
2. **Aucun redimensionnement natif.** Une page ne peut pas être une fenêtre sans décor redimensionnable par le gestionnaire de fenêtres. C'est structurel : le problème que tu décris n'a pas de solution en HTML pur. Les pis-aller (poignée en `div`, `resize: both`, `window.resizeTo`) sont soit moches, soit bloqués par le navigateur.
3. **Pas de « toujours au-dessus » fiable.** `--app` sans décor existe, mais la fenêtre reste gérée comme un onglet : elle perd le focus, passe derrière, et n'a pas de vraie sémantique de fenêtre.

Le navigateur reste excellent pour **l'éditeur de script**, occasionnel et non critique. On peut le garder comme outil secondaire, pas comme moteur d'affichage.

## 3. tkinter — le minimum absolu

**Pour :** 21 Mo, présent partout, aucune dépendance, licence PSF sans contrainte, démarrage ~0,2 s.

**Contre :**
- Pas d'alpha par pixel : la transparence s'applique à **toute la fenêtre**, texte compris. Un fond à 85 % rend le texte à 85 %, ce qui dégrade la lisibilité sur un fond vidéo clair.
- Coins arrondis impossibles sans ruse.
- Le redimensionnement doit être **codé à la main** (détection des bords, curseurs, géométrie), ce qui est faisable mais donne un comportement moins bon que celui du gestionnaire de fenêtres (pas d'aimantation, pas de redimensionnement fluide).
- Rendu du texte correct mais sans finesse (pas de Pango, pas de crénage fin).

**Verdict :** bon plan B si GTK pose problème. Ce n'est pas le choix par défaut parce que le redimensionnement — ton point de douleur principal — y est justement le plus artisanal.

## 4. GTK3 / PyGObject — le choix recommandé

**Pour :**
- **44 Mo**, sans rien installer : `python3-gi` 3.42 et GTK 3.24.33 sont déjà là.
- **Redimensionnement maîtrisé** : la géométrie est calculée par le prompteur sur 8 zones de bord (avec poignées visibles), plutôt que déléguée au gestionnaire de fenêtres. Cela garantit les règles voulues — bord bas immobile, largeur symétrique autour de l'objectif — sans dépendre de Muffin. C'est un peu plus de code, mais c'est testable sans écran.
- **Alpha par pixel** via un visuel RGBA : fond arrondi, dégradés de fondu, ombre légère.
- **Pango + Cairo** : texte net à 75 dpi, ce qui compte sur un écran de 433 mm de large.
- Licence LGPL pour GTK, code du projet libre de toute contrainte (MIT possible).
- Écosystème X11 mature : `set_keep_above`, `set_skip_taskbar`, `set_accept_focus`, formes d'entrée pour le clic-à-travers.

**Contre :**
- Le redimensionnement sans décor demande **deux lignes de code par bord** (8 zones) : c'est peu, mais il faut le faire.
- API verbeuse comparée à Qt.
- GTK3 est en fin de vie (GTK4 est la suite) : sans importance pour un outil personnel sous Mint 21.3, qui restera sur GTK3 des années.

**Verdict :** meilleur rapport légèreté / qualité de fenêtre / zéro installation. **C'est le choix.**

## 5. PyQt5 — le raccourci raisonnable

**Pour :** déjà installé, et surtout **Mirada est écrit en Qt**. Le portage se limite à des renommages d'imports et d'énumérations. En 3 ou 4 heures, on obtient une base testée, avec le suivi vocal, les sections, la calibration et la persistance déjà écrits.

**Contre :**
- **PyQt5 est GPL.** Un fork publié de Mirada (MIT) devrait passer en GPL. Pour un usage strictement personnel, aucune importance ; pour un dépôt public, si.
- 71 Mo au lieu de 44, et on embarque 1 450 lignes dont la moitié ne sert pas.
- On hérite d'une interface pensée pour un autre usage (bandeau en haut, mode flottant, contrôle distant).
- Il faudra **quand même** réécrire la logique d'ancre : c'est le cœur du problème, pas un détail.

**Verdict :** la bonne option si l'objectif est « ça marche ce soir ». Le dossier la garde comme **plan C**, avec la réserve de licence.

## 6. Décision

```
Affichage   : Python 3 + GTK3 (PyGObject)      44 Mo, 0 Mo téléchargé
Rendu       : Cairo — texte pré-rendu dans une surface, puis blit
Audio       : sous-processus arecord + RMS en Python pur
Persistance : JSON (réglages) + fichier .md (script)
Total       : ~700 lignes, 0 dépendance à installer
```

### Pourquoi le pré-rendu Cairo plutôt qu'un widget de texte

Le défilement consiste à décaler verticalement une image. Si le texte est dessiné à chaque image par Pango, on paie la mise en forme 60 fois par seconde — sur un i3-3240, c'est visible.

La bonne méthode :
1. Au chargement (et à chaque changement de largeur ou de police), dessiner **tout le texte** dans une surface Cairo de la largeur du bandeau.
2. À chaque image, copier la tranche visible dans la fenêtre, à l'offset courant.
3. Dessiner par-dessus les éléments fixes (jauge de voix, repère caméra, fondu).

Coût par image : une copie de ~900×280 pixels. Négligeable. C'est la même astuce que les émulateurs de console, et c'est ce qui permet de tenir 60 images/s sur un CPU de 2012 sans transpirer.

### Pourquoi `arecord` plutôt que `sounddevice` + numpy

Mesuré : **0,14 % d'un cœur** pour lire le flux et calculer le RMS en Python pur. `numpy` n'apporte rien ici (1 600 échantillons par bloc, une boucle en `array` va aussi vite) et coûte ~30 Mo de RAM au premier `import`. `sounddevice` ajoute une couche PortAudio dont on n'a pas besoin puisque `arecord` fait le travail.

Bonus : `arecord` permet de choisir la source via `PULSE_SOURCE`, donc on garde le routage PulseAudio de ta machine, avec la possibilité de sélectionner la C270 ou le Realtek.

### Ce qu'on reprend de Mirada (licence MIT, attribution dans le code)

- La conversion RMS → niveau : `niveau = (20·log10(rms) + 60) / 60`, borné à 0..1.
- Le maintien de **450 ms** après le dernier son.
- La calibration par **percentile 90** du bruit + marge.
- Le principe des **redessins adaptatifs** (rapide en défilement, lent au repos).
- L'idée de la géométrie **en pourcentage** de l'écran.

## 7. Ce qu'on n'utilise pas, et pourquoi

| Technologie | Raison du refus |
|---|---|
| Reconnaissance vocale (Vosk, Whisper) | 50 Mo à 1 Go de modèle, CPU massif, et **inutile** : on veut savoir *si* tu parles, pas *ce que* tu dis |
| Electron / Tauri | 150–400 Mo, et Tauri demande Rust + WebKitGTK |
| PySide6 | 81 Mo de téléchargement pour 30 Mo de gain de confort |
| Serveur HTTP de contrôle distant | Surface d'attaque et complexité pour un usage solo |
| Web Audio API | Nécessite un navigateur, donc 378 Mo |

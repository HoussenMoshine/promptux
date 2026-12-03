# 02 — Audit de ta machine

Toutes les valeurs ci-dessous ont été **mesurées sur ta machine**, pas estimées. Le protocole est en annexe (`09-annexe-mesures.md`).

## 1. Matériel

| Poste | Valeur | Conséquence pour le projet |
|---|---|---|
| Processeur | Intel Core i3-3240 @ 3,40 GHz, 2 cœurs / 4 threads (Ivy Bridge) | Suffisant pour du rendu 2D, mais **pas de gras** : éviter les rendus plein écran à 60 fps |
| RAM | 7,7 Go, **3,9 Go disponibles** | Un prompteur à 45 Mo est indolore ; à 380 Mo, il se sent |
| Carte graphique | NVIDIA GF108 / GeForce GT 730 | Pas de décodage matériel moderne (VP9/AV1) : tout ce qui est navigateur coûte du CPU |
| Disque | 96 Go, **13 Go libres (86 % occupé)** | 250 Mo de Qt passent, mais il n'y a pas de marge pour de l'Electron + modèles |
| Écran | **1280×720**, 75 dpi, **433×244 mm** | Contrainte majeure : 1 px = 0,34 mm |
| Session | X11, Cinnamon (Muffin), compositeur actif | Tout est faisable : sans décor, au-dessus, transparence, formes d'entrée |

**Le point clé :** l'écran fait **244 mm de haut**. Un bandeau de 240 px de haut occupe 8 cm, soit un tiers de la hauteur physique. C'est beaucoup, mais c'est le prix d'un texte lisible à 50 cm.

## 2. Écran et bureau — la contrainte qui décide de tout

| Mesure | Valeur |
|---|---|
| Résolution | 1280 × 720 |
| Zone de travail (`_NET_WORKAREA`) | 0, 0, **1280 × 680** |
| Panneau Cinnamon | **en bas**, hauteur **40 px** (`1:0:bottom`) |
| Zone perdue | les 40 px du bas, **exactement là où est ta webcam** |

Autrement dit : ton panneau occupe déjà la bande où tu veux coller le prompteur. Trois solutions :

1. **Déplacer le panneau en haut** (Paramètres → Panneaux → position « Haut »). Deux minutes, et tu récupères 40 px au bon endroit. **Recommandé.**
2. Poser le bandeau **au-dessus** du panneau (bas du bandeau à y = 680). Le texte est alors 40 px plus loin de l'objectif, soit 1,4 cm — négligeable.
3. Faire passer le bandeau **par-dessus** le panneau (fenêtre « always on top » sur une zone du panneau). Possible techniquement, mais tu perds l'horloge et la zone de notification. **À éviter.**

Le projet doit gérer les trois, avec (2) par défaut : c'est le cas qui marche sans rien changer à ton bureau.

## 3. Audio — ce que ton micro donne vraiment

Sources détectées par PulseAudio :

| Source | Périphérique | Niveau de bruit mesuré | Interprétation |
|---|---|---|---|
| `alsa_input.usb-046d_0825_…mono-fallback` | Webcam Logitech C270 (`/dev/video1`) | **0,33** (≈ **−40 dBFS**) | Bruit de fond élevé : gain micro poussé, ou ventilateur proche |
| `alsa_input.pci-…analog-stereo` | Carte mère Realtek | **−0,09** (≈ −65 dBFS) | Quasi muet : micro interne absent ou coupé |
| `default` (via PulseAudio) | dépend du routage | **0,17** (≈ −50 dBFS) | Nettement plus propre que l'accès ALSA direct |

Deux enseignements :

- **Le seuil par défaut de Mirada (≈ −33 dBFS) laisse 7 dB de marge** avec le bruit de la C270. Ça marche, mais c'est juste : un ventilateur qui monte d'un cran et le texte part tout seul.
- **La calibration n'est pas une option, c'est une nécessité.** Et il faut un **seuil adaptatif en continu**, pas seulement au démarrage.

Matériel audio disponible : `libportaudio2` (installé), `pactl`, `arecord`, `ffmpeg`. Aucune installation nécessaire.

## 4. Logiciels déjà présents (le point le plus important)

| Brique | État | Ce que ça permet |
|---|---|---|
| Python 3.10.12 | ✅ | Langage du projet |
| **tkinter** | ✅ | Interface native à **21 Mo** de RAM, zéro dépendance |
| **PyGObject + GTK 3.24.33** | ✅ | Interface native à **44 Mo**, rendu Pango/Cairo, redimensionnement par le WM |
| **PyQt5 5.15.6** (paquet système) | ✅ | Portage direct de Mirada, **71 Mo** |
| numpy 1.26.4, sounddevice | ✅ | Traitement audio (mais non nécessaire, voir plus bas) |
| libportaudio2 | ✅ | Entrée micro |
| Chromium, Firefox, Chrome | ✅ | La solution « page web » existante |
| OBS, guvcview, v4l2-ctl | ✅ | Enregistrement |
| `wmctrl`, `zenity`, `xprop` | ✅ | Contrôle de fenêtres, boîtes de dialogue |
| `xdotool` | ❌ | Non indispensable |

**Aucun téléchargement n'est nécessaire** pour construire ce prompteur, quelle que soit l'option native retenue.

## 5. Empreinte mémoire mesurée (fenêtre 900×300, même contenu)

| Technologie | RAM mesurée | Remarque |
|---|---|---|
| tkinter | **21 Mo** | Le plus léger ; alpha global seulement, coins carrés |
| GTK3 / PyGObject | **44 Mo** | Alpha par pixel, coins arrondis, redimensionnement natif |
| PyQt5 | **71 Mo** | Le plus proche de Mirada |
| PySide6 (Mirada, estimation) | 90–120 Mo | Non mesuré, non installé |
| Chromium `--app` | **378 Mo** (PSS, 10 processus) | La solution HTML actuelle |

Écart entre le plus léger et ta solution actuelle : **×18**. C'est là que se joue la fluidité de ta machine pendant un enregistrement.

## 6. CPU mesuré pour la détection de voix

Boucle Python pure : lecture de `arecord` en 8 kHz mono 16 bits, blocs de 200 ms, RMS en Python (`array` + `math`, sans numpy) :

> **0,008 s de CPU pour 5,8 s d'audio, soit 0,14 % d'un cœur.**

C'est le chiffre qui autorise à **ne pas utiliser numpy ni sounddevice** : un sous-processus `arecord` et 30 lignes de Python suffisent. On économise ainsi deux dépendances et le chargement de numpy au démarrage.

## 7. Contraintes qui en découlent

1. **Zéro téléchargement** : tout est déjà là. Toute solution qui demande 81 Mo doit être justifiée, et elle ne l'est pas.
2. **Pas de navigateur** pour l'affichage pendant l'enregistrement : 378 Mo sur 3,9 Go disponibles, sur un CPU sans décodage vidéo matériel, c'est le pire choix.
3. **Le bas de l'écran est occupé** par le panneau : prévoir l'ancrage au-dessus, et recommander de déplacer le panneau.
4. **244 mm de haut, 75 dpi** : le bandeau doit être large et bas, pas carré ; 3 à 5 lignes visibles maximum.
5. **Micro C270 bruyant** : seuil adaptatif obligatoire, calibration exposée dans l'interface.
6. **OBS est installé** : il faut documenter le cas « capture d'écran » vs « capture caméra » (voir `06`), parce qu'un bandeau X11 apparaît dans une capture d'écran.

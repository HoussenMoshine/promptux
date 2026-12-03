<p align="center">
  <img src="img/promptux-icon.svg" width="140" alt="Logo Promptux">
</p>

<h1 align="center">Promptux</h1>

<p align="center">Téléprompteur minimaliste pour Linux, écrit en Python + GTK3.</p>

Une fenêtre flottante affiche ton script au-dessus de la webcam et défile pendant que tu
parles ; elle s'arrête quand tu te tais. Un éditeur et un explorateur de fichiers intégrés
gèrent les scripts en Markdown, sans quitter l'application.

Pas de pip, pas d'environnement virtuel, pas de navigateur, pas de serveur : uniquement
GTK3 (déjà installé sur les bureaux Linux) et `arecord` pour le micro. Environ 44 Mo de RAM,
démarrage immédiat, aucun accès réseau.

**Version 1.0.0 — 148 tests automatisés, aucun bug connu ouvert.**

---

## Sommaire

- [Aperçu](#aperçu)
- [Pourquoi ce projet](#pourquoi-ce-projet)
- [Fonctionnalités](#fonctionnalités)
- [Compatibilité et dépendances](#compatibilité-et-dépendances)
- [Installation](#installation)
- [Démarrage rapide](#démarrage-rapide)
- [L'éditeur](#léditeur)
- [Le bandeau](#le-bandeau)
- [Suivi par la voix](#suivi-par-la-voix)
- [Markdown interprété](#markdown-interprété)
- [Enregistrer sans voir le prompteur](#enregistrer-sans-voir-le-prompteur)
- [Réglages et fichiers](#réglages-et-fichiers)
- [Comment ça marche](#comment-ça-marche)
- [Tests](#tests)
- [Limites et non-objectifs](#limites-et-non-objectifs)
- [Documentation](#documentation)
- [Licence](#licence)

---

## Aperçu

<p align="center">
  <img src="img/apercu-editeur.jpg" alt="Éditeur et explorateur de scripts de Promptux" width="720">
</p>

<p align="center"><em>L'éditeur, l'explorateur et les scripts Markdown.</em></p>

<p align="center">
  <img src="img/apercu-bandeau.jpg" alt="Bandeau de Promptux en cours de lecture" width="720">
</p>

<p align="center"><em>Le bandeau pendant la lecture, au-dessus de la webcam.</em></p>

## Pourquoi ce projet

Les téléprompteurs existants sont souvent des applications Electron ou Qt de plusieurs
centaines de mégaoctets, pensées pour un studio, pas pour un vieux portable. Ce projet part
de la contrainte inverse : un poste modeste (ici un i3-3240, 7,7 Go de RAM, écran 1280 × 720),
une connexion limitée et l'envie de ne rien télécharger.

Trois principes en découlent :

- **Zéro dépendance Python à installer.** GTK3 et PyGObject sont déjà là sur Linux Mint,
  Ubuntu, Debian, Fedora ou Arch. Aucun `pip install`, aucun `venv`, aucun `node_modules`.
- **Deux fenêtres indépendantes.** L'éditeur reste ouvert pendant la lecture ; le bandeau se
  place, se déplace et se redimensionne librement, y compris au-dessus des autres fenêtres.
- **Le moins de code possible.** ~5 600 lignes, dont un cinquième de tests. Le calcul du
  niveau audio tient en une boucle Python pure, sans numpy.

Le résultat est utilisable pendant un enregistrement OBS : si OBS capture la webcam et non
l'écran, le bandeau est visible pour toi et **absent de la vidéo**.

## Fonctionnalités

- **Bandeau** sans décor, toujours au-dessus, géométrie mémorisée par résolution d'écran.
- **Défilement piloté par la voix** : seuil adaptatif au bruit de fond, jauge, calibration en
  trois secondes, repli propre en vitesse fixe si le micro manque.
- **Éditeur** avec coloration des titres, recherche, sections, statistiques (mots, durée),
  auto-sauvegarde et confirmation avant de perdre des modifications.
- **Explorateur arborescent** : dossiers, sous-dossiers, création, renommage, duplication,
  suppression, masquage temporaire, suivi des changements du disque.
- **Rendu Markdown limité mais soigné** : titres, listes, citations, gras, italique.
- **Image propre** : un raccourci masque tous les éléments d'interface ; il ne reste que le
  texte. Le verrou rend le bandeau traversant par les clics.
- **Réglages complets** : police, couleurs, opacité, ancre, vitesse, source audio,
  calibration.

## Compatibilité et dépendances

| Élément | Requis | Notes |
|---|---|---|
| Système | Linux avec session **X11** | Testé sur Linux Mint 21.3 (Cinnamon), noyau 5.15 |
| Python | 3.10 ou plus récent | Testé avec 3.10.12 |
| Interface | GTK 3.24 + PyGObject | `python3-gi`, `gir1.2-gtk-3.0` |
| Rendu | Pango, PangoCairo, pycairo | `gir1.2-pango-1.0`, `python3-gi-cairo` |
| Micro | `arecord` (alsa-utils) | Facultatif : sans lui, défilement à vitesse fixe |
| Sources audio | `pactl` (pulseaudio-utils) | Facultatif : choix de la source dans les réglages |

**X11 est la seule vraie contrainte de portabilité.** Le bandeau utilise des fonctions X11
pour se placer sans décor, rester au-dessus des autres fenêtres, se déplacer et laisser
passer les clics. Sous Wayland :

- l'éditeur et le suivi vocal fonctionnent ;
- le bandeau s'affiche, mais le compositeur peut ignorer sa position, le garder dans la
  barre des tâches ou refuser de le passer au-dessus des autres fenêtres ; les raccourcis
  clavier du bandeau peuvent aussi ne pas lui être adressés ;
- le clic-à-travers du mode verrouillé n'est pas garanti.

Sur GNOME ou KDE récents, choisis donc une session « X11 » / « Xorg » au login. Sous
Cinnamon (Linux Mint), c'est le défaut.

Aucun matériel particulier n'est exigé : n'importe quelle webcam, aucun GPU, aucun écran
spécifique. L'interface a été dimensionnée pour du 1280 × 720, mais s'adapte aux résolutions
supérieures.

## Installation

### 1. Dépendances système

Sur Debian, Ubuntu et Linux Mint :

```sh
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-pango-1.0 \
                 alsa-utils pulseaudio-utils
```

Sur Fedora :

```sh
sudo dnf install python3-gobject gtk3 pango alsa-utils pulseaudio-utils
```

Sur Arch :

```sh
sudo pacman -S python-gobject gtk3 pango alsa-utils libpulse
```

La plupart de ces paquets sont déjà présents sur une installation de bureau standard :
dans ce cas, aucune installation n'est nécessaire.

### 2. Récupérer et lancer

```sh
git clone https://github.com/HoussenMoshine/promptux.git
cd promptux
./promptux
```

Le lanceur `promptux` n'est qu'un script `sh` qui appelle `python3 src/main.py` : il
fonctionne quel que soit l'emplacement du dossier.

### 3. Ajouter au menu (facultatif)

```sh
mkdir -p ~/.local/bin ~/.local/share/applications
ln -sf "$PWD/promptux" ~/.local/bin/promptux
mkdir -p ~/.local/share/icons/hicolor/scalable/apps
cp img/promptux-icon.svg ~/.local/share/icons/hicolor/scalable/apps/promptux.svg
cp promptux.desktop ~/.local/share/applications/
```

L'entrée de menu appelle simplement `promptux`, trouvé dans le `PATH`, et charge l'icône
`promptux` installée juste au-dessus. Si `~/.local/bin` n'est pas dans ton `PATH`, remplace
le lien par le chemin absolu du lanceur dans le fichier `.desktop`.

## Démarrage rapide

```sh
./promptux                    # fenêtre principale (éditeur)
./promptux --bandeau          # bandeau seul, avec le dernier script
./promptux --bandeau doc.md   # bandeau seul, avec ce script
./promptux --test-audio       # diagnostic du micro, sans interface
./promptux --version
./promptux --help
```

1. Lance `./promptux`.
2. Choisis ou crée un script dans la colonne de gauche. Par défaut, les scripts sont cherchés
   dans `~/Documents/promptux` ; le bouton en haut de la colonne permet de changer de
   dossier (choix mémorisé).
3. Clique sur **Démarrer**. Le bandeau apparaît au-dessus de la barre des tâches, l'éditeur
   reste ouvert.
4. Parle : le texte avance. Tais-toi : il s'arrête après environ une demi-seconde.
5. Reprends la main avec la souris, la molette ou les flèches ; `Espace` relance la lecture.

### Passer d'une fenêtre à l'autre

| Depuis | Vers | Moyen |
|---|---|---|
| Éditeur | Bandeau | Bouton de bascule, ou `Ctrl+P` (lance le bandeau s'il n'existe pas) |
| Bandeau | Éditeur | Bouton fenêtre en haut à droite, ou `Ctrl+E` |
| Bandeau | Fermeture | Bouton **✕**, `Ctrl+Q` ou `Échap` |

Le bouton **✕** reste visible en permanence, même sans survol et même en mode verrouillé :
il n'est jamais nécessaire de tuer le processus.

## L'éditeur

La fenêtre principale combine un explorateur arborescent et un éditeur de texte.

### Explorateur

- Dossiers et sous-dossiers, scripts `.md` et `.txt` uniquement, dossiers affichés en premier,
  tri insensible à la casse.
- **Nouveau script** / **Nouveau dossier**, à la racine ou dans le dossier sélectionné.
- **Renommer** (`F2`, saisie directe dans l'arbre), **dupliquer** (`Ctrl+D`).
- **Masquer (affichage seulement)** : le dossier ou le script disparaît de l'arbre, mais les
  fichiers restent intacts sur le disque. Le bouton œil, ou « Éléments masqués… », permet de
  tout réafficher.
- **Supprimer définitivement** : les fichiers sont réellement effacés. La suppression d'un
  dossier est récursive et demande confirmation en annonçant le nombre de scripts.
- **Ouvrir dans le gestionnaire de fichiers**, **actualiser**.
- L'arbre suit le disque tout seul : un fichier créé, renommé ou supprimé apparaît sans
  cliquer sur « Actualiser ». Un enregistrement de contenu ne fait pas sauter la liste.
- Garde-fou : aucune opération ne peut toucher la racine ni sortir du dossier des scripts
  (chemins `..`, liens symboliques).

### Édition

- Titre avec `*` quand le tampon est modifié ; auto-sauvegarde toutes les 5 secondes.
- Confirmation **Enregistrer / Abandonner / Annuler** avant de fermer ou de changer de
  script.
- Recherche `Ctrl+F` avec compteur `n/total`, `Entrée` / `Maj+Entrée` bouclés, `Échap` pour
  fermer.
- Barre d'état : mots, caractères, durée estimée à 140 mots/minute, nombre de sections,
  ligne du curseur.
- Liste déroulante des sections pour y placer le curseur.
- Police monospace 13 px par défaut, ajustable à `Ctrl` + molette pour la session.

### Raccourcis de l'éditeur

| Raccourci | Effet |
|---|---|
| `Ctrl+N` | Nouveau script |
| `Ctrl+Maj+N` | Nouveau dossier |
| `Ctrl+O` | Ouvrir |
| `Ctrl+S` | Enregistrer |
| `Ctrl+F` | Rechercher |
| `F2` | Renommer l'élément sélectionné |
| `Ctrl+D` | Dupliquer le script sélectionné |
| `Suppr` | Supprimer l'élément sélectionné (confirmation) |
| `Ctrl+P` | Aller au bandeau, le lancer si besoin |

## Le bandeau

| Geste | Effet |
|---|---|
| Glisser le texte | Défiler ; la lecture se met en pause |
| Molette | Défiler (`Maj` : pas fin), molette lisse et trackpad inclus |
| Barre verticale à droite | Attraper la poignée pour sauter à un endroit |
| Glisser un bord ou un coin | Redimensionner (bords sensibles sur 10 px) |
| Poignée en haut au centre | Redimensionner la hauteur |
| `Alt` + glisser, ou glisser le haut | Déplacer |
| `Ctrl` + molette | Redimensionner la largeur |
| `Ctrl` + `Maj` + molette | Redimensionner la hauteur |
| Boutons au survol | Début, reculer, pause, avancer, vitesse − / +, taille S → M → L |
| `↑` / `↓` | Défiler d'un bloc (`Maj` : régler la vitesse) |
| `[` / `]` | Vitesse − / + |
| `+` / `-` | Taille de police − / + |
| `Ctrl+↑` / `Ctrl+↓` | Hauteur du bandeau |
| `Ctrl+←` / `Ctrl+→` | Largeur du bandeau |
| `Début` / `Fin` | Début / fin du script |
| `Page↑` / `Page↓` | Section précédente / suivante |
| `1` – `9` | Aller à la section correspondante |
| `M` | Miroir (texte inversé horizontalement) |
| `H` | Masquer / rétablir tous les éléments au-dessus du texte |
| `Ctrl+1` / `2` / `3` | Tailles compacte / équilibrée / confort |
| `Ctrl+L` | Verrouiller : les clics traversent le texte, sauf ✕ et éditeur |
| `V` | Activer / désactiver le suivi par la voix |
| `Espace` | Pause / reprise |
| `Ctrl+E` | Revenir à l'éditeur |
| `Ctrl+Q` ou `Échap` | Fermer le bandeau |

Le coin inférieur gauche affiche `ligne courante / total` et l'état de lecture :
`voix`, `sans micro` ou `voix OFF` selon le cas.

La **ligne de lecture** reste à une distance fixe du bord bas (160 px par défaut) : quand tu
redimensionnes, le texte s'étend vers le haut et ton regard ne bouge pas.

La position et la taille sont mémorisées par résolution d'écran, la ligne courante par script.
La lecture reprend à la dernière ligne lue, sans compte à rebours.

### Image propre

Pour n'avoir que le texte à l'écran :

- règle « Boutons de commande » sur `jamais` ;
- laisse la barre de progression désactivée ;
- ou appuie sur `H` à tout moment.

Jauge, barre, boutons, poignée et messages disparaissent. Les zones de ✕ et de retour à
l'éditeur restent actives même quand leurs boutons sont masqués. Le mode verrouillé
(`Ctrl+L`) laisse en plus les clics traverser le texte.

## Suivi par la voix

Le bandeau mesure l'énergie du micro, pas les mots : aucun modèle, aucune reconnaissance
vocale, aucun envoi sur le réseau.

- Le bruit de fond est suivi en continu (percentile bas sur une fenêtre glissante).
- Le seuil d'ouverture vaut « bruit + marge » ; le seuil de fermeture est plus bas
  (hystérésis) pour éviter le clignotement.
- Après le dernier son, la lecture continue quelques centaines de millisecondes (maintien).
- Une jauge montre le niveau et le seuil courant.

Réglages → **Voix** permet de choisir la source PulseAudio, la marge, le maintien et
l'hystérésis, puis de **calibrer avec le micro** : trois secondes de silence, trois secondes
de parole. `./promptux --test-audio` affiche les mêmes valeurs en direct, sans interface.

Si `arecord` ou PulseAudio manque, l'application ne casse pas : le bandeau passe en vitesse
fixe et affiche `sans micro`.

## Markdown interprété

| Syntaxe du `.md` | Rendu dans le bandeau |
|---|---|
| `# Titre`, `## Sous-titre` | Titre coloré, utilisable comme section |
| `- item`, `* item` | Liste avec puce `•` |
| `> citation` | Citation entre guillemets |
| `**gras**`, `*italique*` | Gras et italique en ligne, accents gérés |
| ligne vide | Espacement |

Le texte est échappé : un `<` ou un `&` s'affiche tel quel. Ce n'est pas un moteur Markdown
complet — c'est un sous-ensemble volontairement limité, suffisant pour un script lu à voix
haute.

## Enregistrer sans voir le prompteur

Un bandeau X11 est une fenêtre normale : **il est visible dans une capture d'écran**, mais
jamais dans une capture de périphérique vidéo.

**Méthode à utiliser dans OBS :**

1. Sources → `+` → **Périphérique de capture vidéo (V4L2)**.
2. Choisis la webcam (par exemple `/dev/video0` ou `/dev/video1`).
3. **Ne pas** ajouter « Capture d'écran (XSHM) » ni « Capture d'écran (XComposite) ».

OBS n'enregistre alors que ce que voit l'objectif. Le prompteur reste visible pour toi et
n'existe pas dans le fichier vidéo. C'est aussi la configuration la plus légère : OBS ne
compose pas le bureau.

Si tu dois absolument enregistrer l'écran, X11 n'offre aucun moyen standard d'exclure une
fenêtre d'une capture. Les solutions sont de capturer une fenêtre précise, de recadrer la
capture, ou de verrouiller le bandeau (`Ctrl+L`) et de le déplacer hors de la zone capturée.

Vérification rapide : fais un essai de cinq secondes, relis la vidéo. Si le bandeau
apparaît, la source OBS est une capture d'écran.

## Réglages et fichiers

| Fichier | Rôle |
|---|---|
| `~/.config/promptux/reglages.json` | Réglages, géométrie par résolution, positions par script |
| `~/.config/promptux/dernier.md` | Sauvegarde du dernier script |
| `~/Documents/promptux/*.md` | Scripts par défaut (dossier modifiable) |

Au premier lancement, les réglages de l'ancien nom (`~/.config/prompteur`) sont relus
une fois, puis réécrits au nouvel emplacement. Rien à migrer à la main.

Le chemin de configuration respecte `XDG_CONFIG_HOME`. Les écritures sont atomiques : jamais
de fichier à moitié écrit. Un fichier de réglages corrompu ou incomplet est validé et complété
au chargement, avec des bornes pour chaque valeur.

Aucune donnée ne quitte la machine. L'application ne fait aucune requête réseau, ne lit aucun
cookie, n'envoie aucune statistique.

## Comment ça marche

```
promptux/
├── promptux                  lanceur sh (python3 src/main.py)
├── promptux.desktop          entrée de menu
├── img/                      logo et captures d'écran
├── src/
│   ├── main.py               point d'entrée et options de ligne de commande
│   ├── editeur.py            fenêtre principale, explorateur, aide, réglages
│   ├── bandeau.py            fenêtre du prompteur, états et entrées
│   ├── rendu.py              dessin Cairo/Pango, fondus, overlays, icônes
│   ├── audio.py              capture micro, RMS, détecteur adaptatif, calibration
│   ├── script.py             lecture/écriture, découpage, opérations de fichiers
│   ├── geometrie.py          bornes, bords, déplacement, presets, ancre
│   └── config.py             réglages, validation, géométrie mémorisée
├── tests/                    148 tests, sans affichage ni micro
└── documentation/            étude initiale, architecture, journal, handoff
```

**Un seul processus, une seule boucle.** Pas de thread : `arecord` écrit dans un tube, lu
par `GLib.io_add_watch`. Le défilement et le rendu sont des timers GLib. Il n'y a donc ni
verrou, ni risque de gel au moment de fermer la fenêtre.

**Séparation nette entre logique et interface.** Tout ce qui peut être testé sans écran est
isolé : découpage du Markdown, géométrie, détecteur de parole, opérations de fichiers,
validation des réglages. Les tests n'ouvrent aucune fenêtre et ne touchent pas au micro.

**Une seule table pour les commandes.** Boutons, raccourcis et gestes sont décrits dans des
tables (`BOUTONS`, `RACCOURCIS`, `TOUCHES_*`, `GESTES_*`) qui alimentent à la fois le
dispatch, l'aide intégrée et les tests. Une touche documentée mais non traitée (ou l'inverse)
fait échouer la suite.

**Rendu direct.** Le bandeau dessine avec Cairo et Pango, sans WebView ni moteur HTML. Les
fondus haut/bas, la jauge, les overlays et les icônes sont des primitives dessinées à la
demande, ce qui garde la consommation autour de quelques pour cent d'un cœur.

**Audio sans numpy.** Blocs PCM de 100 ms, RMS en Python pur : mesuré à environ 0,14 % d'un
cœur. `numpy` coûterait ~30 Mo de RAM pour un gain nul sur 1 600 échantillons.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

148 tests, environ 0,15 s, sans interface, sans micro et sans écriture dans la configuration
réelle. Ils couvrent l'audio, la géométrie et le défilement, les scripts et l'explorateur
(masquage, garde-fous, opérations de fichiers), la configuration, les tables de boutons et de
raccourcis, le rendu Markdown et les états du bandeau.

Pour un contrôle visuel headless :

```sh
xvfb-run -s "-screen 0 1280x720x24" ./promptux
```

## Limites et non-objectifs

- **X11 uniquement pour le placement du bandeau** (voir [Compatibilité](#compatibilité-et-dépendances)).
- Pas de contrôle depuis un téléphone, pas de multi-écran, pas de synchronisation cloud.
- Pas de reconnaissance de mots : le défilement suit l'énergie de la voix, pas le texte lu.
- Pas d'enregistrement vidéo : OBS ou un autre outil s'en charge.
- Pas de moteur Markdown complet, pas d'images, pas de tableaux.
- Pas de version Windows ou macOS : le code repose sur GTK3/X11 et `arecord`.
- Fonctions volontairement absentes : menu contextuel du bandeau, aperçu des sections pour
  les scripts longs, presets de largeur exposés dans l'interface.

## Documentation

Le dossier [`documentation/`](documentation/README.md) contient :

- [`HANDOFF.md`](documentation/HANDOFF.md) — état fonctionnel, décisions à ne pas défaire,
  pièges ;
- [`PLAN.md`](documentation/PLAN.md) — journal des incréments ;
- `01` à `10` — étude initiale : audits, comparaison avec Mirada, choix techniques,
  architecture, ergonomie 1280 × 720, audio, OBS. Ces documents sont des archives datées :
  ils emploient le nom de travail « Prompteur ».
- [`PLANIFICATION.md`](documentation/PLANIFICATION.md) — périmètre initial.

## Licence

[MIT](LICENSE) © 2026 Houssen Moshinaly.

Le projet est indépendant : il ne reprend pas le code de Mirada (MIT), dont l'audit a
seulement servi à éviter certains défauts.

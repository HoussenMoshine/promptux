# HANDOFF — état fonctionnel du projet

Mis à jour : 3 décembre 2026 (renommage Promptux et publication).

## En une ligne

Promptux, téléprompteur GTK3 léger piloté par la voix : éditeur de scripts, explorateur de fichiers et
bandeau au-dessus de la webcam. **148 tests verts, aucun bug connu ouvert.**

## À lire avant tout

| Document | Rôle |
|---|---|
| `documentation/HANDOFF.md` | ce fichier : état fonctionnel et consignes de reprise |
| `README.md` | présentation, installation, mode d'emploi (racine du projet) |
| `documentation/PLAN.md` | journal des incréments réalisés |
| `documentation/README.md` | index de la documentation |

## Vérification

```sh
python3 -m unittest discover -s tests      # 148 tests, 0 échec, ~0,15 s
./promptux                                # lancement normal
```

Aucun test n'écrit dans `~/.config/promptux/` ni ne demande d'affichage ou de micro.

Contrôles de la dernière session, sous `xvfb-run -s "-screen 0 1280x720x24"` :
masquer le dossier du script ouvert puis le réafficher, création et suppression de fichier
pendant que la fenêtre tourne, écriture de contenu sans reconstruction, aide mesurée à
680 × 576 px sur l'écran 1280 × 720, bouton « Bandeau » lancé depuis l'éditeur, démarrage
réel de `src/main.py`.

## État fonctionnel

### Éditeur — `src/editeur.py`

- Ouverture d'un script par clic dans l'arbre, `Ctrl+O`, ou dernier script mémorisé.
- Enregistrement `Ctrl+S`, « Enregistrer sous » si le script n'a pas de chemin, auto-sauvegarde
  toutes les 5 s quand le tampon est modifié ; titre avec `*` et confirmation
  Enregistrer / Abandonner / Annuler avant de fermer ou de changer de script.
- Nouveau script `Ctrl+N`, nouveau dossier `Ctrl+Maj+N`, renommage inline `F2`,
  duplication `Ctrl+D`, suppression `Suppr` (confirmation annonçant le nombre de scripts).
- Recherche `Ctrl+F` : compteur `n/total`, `Entrée` / `Maj+Entrée` bouclés, `Échap` ferme.
- Barre d'état permanente : mots, caractères, durée estimée, nombre de sections, ligne du
  curseur. Liste déroulante « sections » qui place le curseur.
- Police monospace 13 px par défaut, ajustable à la molette avec `Ctrl` (session seulement).
- Réglages complets en trois onglets (Lecture, Apparence, Voix) + calibration du micro.
- Aide défilante (`Aide`), dimensionnée à 85 % × 80 % de l'écran utile : ne dépasse plus.

### Explorateur — `src/editeur.py` + `src/script.py`

- Arborescence dossiers/sous-dossiers, scripts `.md` / `.txt` uniquement, dossiers d'abord,
  tri insensible à la casse, dossiers ouverts et sélection conservés à chaque reconstruction.
- Clic droit : nouveau script/dossier ici, ouvrir, renommer, dupliquer, masquer,
  supprimer définitivement, ouvrir dans le gestionnaire, éléments masqués, actualiser.
  Un clic droit dans le vide désélectionne (aucune action sur une sélection fantôme).
- **Masquer = disparaître** : la ligne quitte l'arbre, le fichier reste sur le disque. Aucune
  exception, même pour le dossier du script ouvert. « Éléments masqués… » (bouton œil)
  liste les masques avec « Réafficher » et « Tout réafficher ».
- Le badge « Scripts · N masqué(s) » ne compte que les masques encore présents sur le disque ;
  un masque orphelin est purgé des réglages à la reconstruction suivante.
- **Suivi du disque** : un `Gio.FileMonitor` par dossier affiché, reconstruction différée de
  400 ms, uniquement si les chemins changent (les enregistrements de contenu ne font pas
  sauter la liste). « Actualiser » reste disponible en secours.
- Garde-fou : toute action (y compris `preparer_action`) refuse la racine et tout chemin hors
  du dossier des scripts ; les chemins `.` / `..` et les liens sortants sont écartés.
- Dossier racine choisi par sélecteur, mémorisé ; largeur du panneau mémorisée.

### Bandeau — `src/bandeau.py` + `src/rendu.py`

- Fenêtre sans décor, au-dessus des autres, géométrie mémorisée par résolution d'écran.
- Défilement continu, vitesse `[` `]`, pause/reprise `Espace`, pause au survol en option.
- Suivi par la voix (jauge + seuil adaptatif) activable `V` ; repli en vitesse fixe si le
  micro ou PulseAudio manque.
- Molette lisse et `Maj+molette` (pas fin), glisser le texte, poignée de la barre latérale,
  bords et coins sur 10 px, `Alt+glisser` pour déplacer.
- `Ctrl+1/2/3` tailles S/M/L, `Ctrl+flèches` largeur/hauteur, `Ctrl+molette` redimensionne.
- `Page↑/Page↓` et `1`–`9` sections, `Début/Fin`, `M`, `+/-`, `Ctrl+L` verrou
  (témoin persistant, clics traversants sauf ✕ et éditeur), `Ctrl+E` éditeur, `Ctrl+Q` /
  `Échap` fermer.
- « Image propre » : `H` masque ou rétablit tous les HUD ; combinaison
  commandes = `jamais` + progression désactivée pour ne garder que le texte.
- Ligne courante enregistrée à chaque pause, restaurée au lancement (sans compte à rebours).
- Rendu Markdown limité : titres = sections, listes `•`, citations, `**gras**`, `*italique*`,
  échappement de `<` et `&`, fondus haut/bas, jauge, repere caméra, messages.

### Voix — `src/audio.py`

- Capture `pactl`/`arecord`, RMS et conversion en niveau, détecteur à bruit adaptatif
  (marge, hystérésis, maintien), calibration silence/parole en 2 × 3 s, liste des sources.

### Configuration — `src/config.py`

- `~/.config/promptux/reglages.json` validé et complété à chaque chargement (bornes,
  couleurs, choix, booléens), écriture atomique. Masques et positions par script.
- Géométrie du bandeau mémorisée par clé `largeurxhauteur` de la zone utile.

## Corrections de la session du 2 décembre 2026

| Bug signalé | Cause | Correction |
|---|---|---|
| Masquer/réafficher laissait le dossier avec « (masqué) » | `_masques_effectifs()` exemptait le script ouvert et ses dossiers parents | supprimée ; `_masques_actifs()` applique tous les masques, suffixe retiré |
| Nombre de fichiers d'un dossier parfois faux | aucun suivi du disque, reconstruction seulement sur certains clics | `Gio.FileMonitor` + reconstruction différée 400 ms + comparaison de chemins |
| Badge « N masqué(s) » gonflé | masques pointant vers des fichiers supprimés | `script_mod.masques_valides()` + purge des masques orphelins |
| Bouton « Bandeau » (double flèche) muet | désactivé tant qu'aucun bandeau n'existait | toujours actif ; lance le bandeau s'il manque |
| Aide plus haute que l'écran | `Gtk.MessageDialog` grandit avec son texte | `Aide` : zone défilante bornée à 85 % × 80 % de l'écran utile |

## Décisions à ne pas défaire

- GTK3/PyGObject sans pip : ~44 Mo RAM, zéro téléchargement sur connexion limitée.
- Toute action d'interface passe par une table testable sans affichage (`BOUTONS`,
  `RACCOURCIS`, `TOUCHES_EDITEUR`, `TOUCHES_BANDEAU*`, `GESTES_*`) : l'aide et les tests
  lisent les mêmes tables.
- Suppression, renommage et masquage calculent leur cible dans une fonction pure
  (`cible_action`, `preparer_action`) : jamais d'action sur une sélection fantôme.
- Masquer ne touche pas au disque et ne fait aucune exception : le script ouvert reste ouvert
  dans l'éditeur même si sa ligne quitte l'arbre.
- Durée de lecture estimée en mots/minute (`mots_par_minute`/`vitesse_lecture`, repli 140),
  jamais depuis `conf["vitesse"]` qui est une vitesse de défilement en px/s.
- OBS doit capturer un périphérique vidéo (V4L2), jamais l'écran.

## Restes connus — pas des bugs ouverts

- OBS : essai V4L2 sur `/dev/video1` (5 s) à refaire sur la machine, jamais en capture d'écran.
- Fonctions non demandées, non faites : mode « image propre » sans réglage préalable dans le
  bandeau (couvert par `H` + réglages), menu contextuel du bandeau, overlay de sections pour
  scripts longs, presets de largeur exposés en interface, reflow ancré pendant un
  redimensionnement, témoin « micro prêt » qui ne teste pas réellement la capture.
- Vérification à l'usage réel (écran, webcam, OBS) : dernière étape avant de considérer la
  version 1.0 figée.

## Préparation de la publication GitHub (faite)

- `README.md` réécrit : présentation, compatibilité (X11 obligatoire, Wayland dégradé),
  installation par distribution, utilisation, architecture, tests, limites.
- `LICENSE` MIT (© 2026 Houssen Moshinaly) et `.gitignore`.
- `promptux.desktop` ne contient plus de chemin absolu : `Exec=promptux` / `TryExec=promptux`,
  icône installée sous le nom `promptux`,
  le lanceur étant installé dans `~/.local/bin` (voir le README).
- Chemins absolus retirés de ce fichier ; les documents `01` à `10` restent des archives
  datées et gardent leurs références à la machine d'origine.
- Dépôt git non initialisé à ce stade : `git init` puis premier commit avant `git remote add`.
- Renommage « Prompteur » → « Promptux » : lanceur, `.desktop`, titres, aide, chemins
  (`~/.config/promptux`, `~/Documents/promptux`). Les réglages de `~/.config/prompteur`
  sont relus une fois par `config.charger()` (test `test_migration_depuis_ancien_nom`).
- Logo `img/promptux-icon.svg` (fond blanc arrondi) et captures `img/apercu-*.jpg`.

## Arborescence

```
promptux/
├── promptux                  lanceur sh (python3 src/main.py)
├── promptux.desktop
├── README.md                 présentation et mode d'emploi
├── LICENSE                   licence MIT
├── .gitignore
├── img/                      logo et captures d'écran
├── documentation/            toute la documentation
│   ├── HANDOFF.md            ← ce fichier
│   ├── PLAN.md               journal des incréments
│   ├── PLANIFICATION.md      planification initiale
│   └── 01…10-*.md            étude initiale (audits, architecture, UX, audio, OBS)
├── src/
│   ├── main.py               point d'entrée (éditeur, --bandeau, --test-audio)
│   ├── editeur.py            fenêtre principale, explorateur, aide, réglages
│   ├── bandeau.py            fenêtre du prompteur
│   ├── rendu.py              dessin Cairo/Pango, fondus, overlays, icônes
│   ├── audio.py              capture micro, RMS, détecteur, calibration
│   ├── script.py             lecture/écriture, découpage, opérations de fichiers
│   ├── geometrie.py          bornes, bords, déplacement, presets, ancre
│   └── config.py             réglages, validation, géométrie mémorisée
└── tests/                    9 fichiers, 148 tests, sans affichage
```

## Pièges

- Ne jamais écraser les réglages réels en test headless : rediriger les écritures vers
  `/tmp/opencode/`.
- Pas de `SMOOTH_SCROLL` sur cette version de GTK : utiliser `Gdk.ScrollDirection.SMOOTH`
  avec `delta_y`.
- Ne pas confondre Masquer (affichage) et Supprimer (réel).
- Ne pas réintroduire d'exception « script ouvert toujours visible » : c'est le bug corrigé.
- Sur la machine de l'utilisateur, les trois dossiers de `Scripts de rêve` sont actuellement
  masqués : l'explorateur apparaît vide au lancement, avec « Scripts · 3 masqué(s) ».
  Réafficher par le bouton œil → « Éléments masqués… » → « Tout réafficher ».
- Un seul codeur par fichier : `editeur.py` et `bandeau.py`/`config.py` ne se travaillent pas
  en parallèle.

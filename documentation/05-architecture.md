# 05 — Architecture proposée

## 1. Vue d'ensemble

Un seul processus Python, **deux fenêtres**, aucune dépendance à installer.

```
┌──────────────────────────────────────────────────────────────┐
│  prompteur (CLI)                                             │
│                                                              │
│  ┌────────────────────┐        ┌──────────────────────────┐  │
│  │ Fenêtre principale │        │  Bandeau (overlay)       │  │
│  │ (normale, GTK)     │───────▶│  sans décor, au-dessus   │  │
│  │                    │  lance │  ancré au-dessus du      │  │
│  │ • liste de scripts │        │  panneau / de la caméra  │  │
│  │ • éditeur de texte │        │                          │  │
│  │ • réglages         │        │  texte défilant + jauge  │  │
│  │ • ▶ Démarrer       │        │  de voix + repère caméra │  │
│  └────────────────────┘        └──────────────────────────┘  │
│           │                                  ▲               │
│           │                                  │               │
│      ┌────▼─────┐   ┌──────────┐   ┌─────────┴────────┐      │
│      │ config   │   │  script  │   │  audio (arecord) │      │
│      │  .json   │   │   .md    │   │  → niveau 0..1   │      │
│      └──────────┘   └──────────┘   └──────────────────┘      │
└──────────────────────────────────────────────────────────────┘
```

Deux façons de lancer :

- `prompteur` → fenêtre principale, on choisit un script, on démarre.
- `prompteur --bandeau script.md` → bandeau seul, sans éditeur. C'est le mode à mettre dans un raccourci clavier ou au démarrage de session.

## 2. Arborescence

```
prompteur-leger/
├── README.md                 (ce dossier)
├── prompteur                 script de lancement (2 lignes)
├── prompteur.desktop         entrée de menu
├── src/
│   ├── main.py               CLI, application GTK, câblage
│   ├── config.py             réglages, valeurs par défaut, validation, sauvegarde atomique
│   ├── script.py             lecture/écriture .md, lignes typées, sections, reprise
│   ├── audio.py              arecord, niveaux, seuil adaptatif, calibration
│   ├── geometrie.py          bords, redimensionnement, aimantation, presets (pur)
│   ├── bandeau.py            fenêtre overlay, ancre, défilement, événements
│   ├── rendu.py              surfaces Cairo, Markdown en ligne, fondus, HUD
│   ├── editeur.py            fenêtre principale, réglages, calibration
│   └── main.py               CLI, application, câblage
└── tests/
    ├── test_audio.py         niveaux, seuil, calibration (sans micro)
    ├── test_config_script.py configuration, persistance, parsing, statistiques
    ├── test_geometrie.py     ancre, aimantation, bornes (sans GTK)
    └── test_rendu.py         gras/italique, accents, mise en page, cache
```

**Règle de découpage** (celle qui rend Mirada agréable) : `config`, `script`, `audio` et la géométrie **ne dépendent pas de GTK** et se testent sans interface. Seuls `bandeau`, `rendu`, `redimension` et `editeur` touchent à GTK.

## 3. Responsabilités des modules

| Module | Fait | Ne fait pas |
|---|---|---|
| `main.py` | Analyse des arguments, création de la fenêtre demandée, boucle GLib | Aucune logique métier |
| `config.py` | Charge/valide/sauvegarde `~/.config/prompteur/reglages.json` | Aucun accès GTK |
| `script.py` | Lit le `.md`, découpe en lignes typées (titre/corps/liste/citation/vide), calcule les sections, mémorise la position de reprise | Aucun rendu |
| `audio.py` | Lance `arecord`, lit des blocs de 100 ms, calcule le niveau, maintient le seuil adaptatif, expose « parle / silence » | Aucun affichage |
| `bandeau.py` | Fenêtre sans décor, géométrie, ancre, offset, état de lecture, événements clavier/souris | Aucun dessin de texte |
| `rendu.py` | Surface pré-rendue, copie de la tranche visible, interprétation du gras/italique en ligne, fondus, jauge, repère caméra, compte à rebours | Aucune décision |
| `redimension.py` | Détection des bords, curseurs, `begin_resize_drag`, presets, aimantation, verrou clic-à-travers | Aucun texte |
| `editeur.py` | Zone de texte, liste des scripts, formulaire de réglages, bouton Démarrer | Aucun défilement |

## 4. Contrats entre modules

Sans code, mais avec les signatures qui fixent les frontières :

**Audio → Bandeau**
- `demarrer(device)` → booléen
- `arreter()`
- état exposé en continu : `niveau` (0..1 lissé), `parle` (booléen), `seuil` (0..1), `bruit` (0..1), `erreur` (texte)
- `calibrer(duree)` → sensibilité proposée, niveau de bruit, alerte si trop bruyant
- `lister_peripheriques()` → liste (nom, libellé lisible)

**Bandeau → Rendu**
- `offset` (float, pixels), `hauteur_texte` (int), `largeur` (int), `ancre` (int, distance au bord bas), `etat` (énuméré), `niveau`, `parle`

**Redimension → Bandeau**
- `geometrie_courante` (x, y, largeur, hauteur)
- `demander_redimensionnement(bord)` — délégué au WM
- `appliquer_preset(petit|moyen|grand)`
- `verrouiller(booléen)`

**Script → Bandeau**
- `lignes` (liste typée), `sections` (liste de (nom, index de ligne)), `position_reprise` (index de ligne)

## 5. Flux de données

```
arecord (16 kHz, mono, S16)
   │  blocs de 100 ms
   ▼
audio.py : RMS → dBFS → niveau 0..1
   │        lissage (attaque 1.0, retombée 0.15)
   │        bruit de fond glissant (percentile 20 sur 10 s)
   │        seuil = max(réglage, bruit + 8 dB)
   │        maintien 450 ms
   ▼
état « parle » ────────────────┐
                               ▼
bandeau.py : si parle et non en pause
             offset += vitesse_px_s × dt
                               │
                               ▼
rendu.py : copie de la surface à (0, offset − ancre)
           + jauge de voix + repère caméra + fondu haut/bas
```

Fréquence de rafraîchissement :

| Situation | Intervalle | Images/s |
|---|---|---|
| Défilement | 16 ms | ~60 |
| À l'écoute, immobile (jauge animée) | 50 ms | 20 |
| En pause / verrouillé | 250 ms | 4 |
| Fenêtre masquée | 1000 ms | 1 |

## 6. Machine à états

| État | Entrée | Sortie | Comportement |
|---|---|---|---|
| `prêt` | script chargé | Démarrer | Bandeau affiché, texte immobile, compte à rebours proposé |
| `compte` | Démarrer | 3 s écoulées | Chiffre au centre, pas de défilement, micro déjà actif |
| `ecoute` | fin du compte | premier son | Texte immobile, jauge vivante |
| `defile` | son détecté | silence > 450 ms, pause, fin | Défilement à la vitesse réglée |
| `maintien` | silence court | son détecté | **Continue de défiler** (450 ms), évite les à-coups entre mots |
| `pause` | Espace, clic, survol (option) | Espace | Immobile, jauge vivante |
| `verrou` | raccourci | même raccourci | Poignées masquées, clic traverse la fenêtre |
| `fini` | dernière ligne passée | Retour, Début | Immobile, indicateur discret |

Transitions interdites, à traiter explicitement :
- micro perdu en cours de route → `pause` + message dans le bandeau, jamais un gel silencieux ;
- changement de résolution ou de panneau → recalcul de géométrie **sans** perdre l'offset ;
- redimensionnement en cours de lecture → l'offset est conservé, l'ancre reste à la même distance du bas.

## 7. Persistance

| Fichier | Contenu | Format |
|---|---|---|
| `~/.config/prompteur/reglages.json` | Tous les réglages (voir tableaux `06` et `07`) | JSON validé, écriture atomique (fichier temporaire + renommage) |
| `~/.config/prompteur/dernier.md` | Dernier script, sauvegarde automatique toutes les 5 s | Markdown |
| `~/Documents/prompteur/*.md` | Bibliothèque de scripts (dossier choisi par toi) | Markdown |
| `reglages.json` → `geometrie` | Position et taille par résolution d'écran | `{"1280x680": [x, y, l, h]}` |

La clé par résolution évite le piège classique : un bandeau réglé sur un écran 1920×1080 qui déborde sur 1280×720.

## 8. Contraintes de qualité

- **Aucune écriture disque pendant le défilement** : la sauvegarde du script s'arrête quand le bandeau s'ouvre.
- **Aucune allocation dans la boucle de rendu** : la surface Cairo est créée une fois, réutilisée.
- **Aucun thread** : la lecture de `arecord` passe par `GLib.io_add_watch` sur le descripteur du tube. Un seul fil d'exécution, donc aucun verrou, aucun risque de gel.
- **Une seule instance** : au deuxième lancement, on active la fenêtre existante au lieu d'en créer une.
- **Démarrage à froid < 1 s** (import de `gi` compris).
- **Aucun accès réseau.**

## 9. Ce que le projet ne fera pas

- Contrôle depuis le téléphone (le serveur HTTP de Mirada).
- Reconnaissance de mots, sous-titres, synchronisation avec une voix de synthèse.
- Enregistrement vidéo : OBS est déjà là et fait ça mieux.
- Multi-écran simultané (un seul bandeau, sur un seul écran — le tien).
- Thèmes exotiques : clair et sombre, c'est tout.

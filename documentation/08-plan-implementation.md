# 08 — Plan d'implémentation

## Principe de progression

Chaque phase se termine par quelque chose qui **fonctionne et se mesure**. Aucune phase ne dépend d'une phase ultérieure pour être utile. Si le projet s'arrête après la phase 3, tu as déjà un prompteur utilisable.

---

## Phase 0 — Validation technique (30 min) · GO / NO-GO

**Objectif :** vérifier les trois hypothèses risquées avant d'écrire quoi que ce soit de définitif.

| Test | Attendu | Si échec |
|---|---|---|
| Fenêtre GTK sans décor, collée au-dessus du panneau, toujours au-dessus | Reste au-dessus d'OBS et du navigateur | Plan B : tkinter |
| Redimensionnement par les bords via `begin_resize_drag` sous Muffin | Glisser fluide, aimantation, pas de saut | Plan B : zones de bord codées à la main |
| Bandeau + `arecord` + défilement pendant 60 s | Aucune saccade, CPU < 5 % | Revoir le pré-rendu Cairo |

**Livrable :** un fichier de ~100 lignes, jetable, avec un texte factice.
**Critère de sortie :** les trois tests passent, et la consommation mesurée (`ps`, `top`) reste sous 60 Mo et 5 % de CPU.

> C'est la phase la plus importante du plan. Toute la suite repose sur ces trois paris, et elle coûte une demi-heure.

---

## Phase 1 — Socle (2 h)

- `config.py` : réglages JSON, valeurs par défaut, validation, écriture atomique.
- `script.py` : lecture/écriture Markdown, découpage en lignes typées, extraction des sections `#`, statistiques (mots, durée estimée).
- `main.py` : arguments `--bandeau`, `--script`, `--version`, instance unique.
- Lanceur `prompteur` + `prompteur.desktop`.

**Critère de sortie :** `prompteur --bandeau mon-script.md` affiche le bandeau avec le texte, sans interface. Les tests de `script.py` passent.

---

## Phase 2 — Audio (3 h)

- `audio.py` : lancement d'`arecord`, lecture par `GLib.io_add_watch` (aucun thread), calcul du niveau, lissage.
- Bruit de fond glissant, seuil adaptatif, hystérésis, maintien.
- Calibration manuelle et liste des sources PulseAudio.
- Tests unitaires sur les fonctions pures : niveau, seuil, calibration (sans micro, avec des séries de valeurs injectées).

**Critère de sortie :** un mode `--test-audio` affiche en continu le niveau, le bruit estimé, le seuil et l'état « parle ». Tu vérifies à l'oral que le mot « parle » s'allume et s'éteint correctement, sans faux positifs sur le clavier.

---

## Phase 3 — Rendu et défilement (4 h)

- `rendu.py` : surface Cairo pré-rendue, blit de la tranche visible, fondus haut/bas, jauge de voix, repère caméra, compte à rebours.
- `bandeau.py` : ancre à distance fixe du bas, moteur de défilement, machine à états, raccourcis clavier de lecture.
- Mesure et réglage du budget par image.

**Critère de sortie :** lecture complète d'un script de 800 mots, texte qui s'arrête quand tu te tais, reprise immédiate quand tu reparles. CPU mesuré < 4 % en défilement, < 1 % à l'arrêt.

> À ce stade, le prompteur est **utilisable**. La suite est du confort.

---

## Phase 4 — Fenêtre et redimensionnement (4 h)

- `redimension.py` : 8 zones de bord, poignées visibles, presets S/M/L, aimantation, bornes.
- Règles : bord bas immobile, largeur symétrique autour de l'axe caméra.
- Verrou et clic-à-travers.
- Déplacement (`Alt+glisser`, barre haute).
- Persistance par résolution, réaction aux changements d'écran et de panneau.

**Critère de sortie :** checklist de redimensionnement complet (8 bords, 4 coins, clavier, molette, presets, aimantation, verrou), sans un seul saut visuel ni perte de la ligne de lecture.

---

## Phase 5 — Éditeur (3 h)

- `editeur.py` : fenêtre normale, liste des scripts, zone de texte, formulaire de réglages, bouton Démarrer.
- Sauvegarde automatique toutes les 5 s, mais **suspendue quand le bandeau est ouvert**.
- Reprise à la dernière position connue.

**Critère de sortie :** écrire un script, fermer, rouvrir, retrouver le texte et la position.

---

## Phase 6 — Finition (2 h)

- Table unique des raccourcis (affichage et liaison issues de la même source).
- Aide intégrée (une fenêtre, pas de page web).
- Entrée de menu, icône, lancement direct.
- Notes OBS et capture d'écran.
- `README` d'utilisation en français.

**Critère de sortie :** installation en trois commandes, lancement depuis le menu Cinnamon, aucune fenêtre parasite au démarrage.

---

## Total

| Phase | Durée | Cumul |
|---|---|---|
| 0 | 0,5 h | 0,5 h |
| 1 | 2 h | 2,5 h |
| 2 | 3 h | 5,5 h |
| 3 | 4 h | 9,5 h |
| 4 | 4 h | 13,5 h |
| 5 | 3 h | 16,5 h |
| 6 | 2 h | 18,5 h |

En pratique : **4 à 6 sessions**, avec un outil utilisable dès la session 2.

---

## Tests

### Unitaires (sans interface, sans micro)

| Cible | Cas |
|---|---|
| Niveau | RMS nul, RMS maximal, valeurs intermédiaires, valeurs négatives improbables |
| Seuil | Bruit stable, bruit qui monte, silence total, voix qui dure 80 % du temps |
| Calibration | Série propre, série avec un clic isolé, série trop bruyante |
| Script | Titres `#`, lignes vides, texte avec `<` et `&`, fichier vide, fichier de 5 000 lignes |
| Géométrie | Ancre bornée, bord bas immobile, aimantation, résolution inconnue |

### Manuels (checklist à cocher à chaque version)

1. Redimensionner par les 8 bords et les 4 coins : pas de saut, la ligne de lecture ne bouge pas.
2. Élargir : le bandeau grandit symétriquement autour de l'axe caméra.
3. Aimantation : approcher le bord du panneau à 5 px, il colle.
4. Verrou : les clics traversent vers la fenêtre en dessous.
5. Focus : le bandeau ne vole pas le focus au démarrage ; OBS garde ses raccourcis globaux.
6. Micro débranché : message clair, pas de gel silencieux.
7. Changement de résolution (`xrandr -s 1024x768`) : le bandeau se replace sans perdre l'offset.
8. Capture OBS en périphérique vidéo : le bandeau n'apparaît pas.
9. 30 minutes de lecture continue : pas de fuite mémoire (RSS stable).
10. Script de 5 000 lignes : ouverture < 1 s, défilement fluide.

---

## Risques

| Risque | Probabilité | Impact | Parade |
|---|---|---|---|
| Redimensionnement sans décor capricieux sous Muffin | Moyenne | Élevé | Phase 0 ; plan B tkinter avec zones codées |
| Micro C270 trop bruyant | Moyenne | Moyen | Seuil adaptatif + baisse du gain dans `pavucontrol` |
| Espace écran insuffisant (bandeau qui mange l'aperçu) | Certaine | Faible | Presets S/M, transparence, verrou |
| Le bandeau apparaît dans un enregistrement d'écran | Certaine si capture d'écran | Moyen | Documenté : capturer le périphérique vidéo, pas l'écran |
| GTK3 déprécié à terme | Faible | Faible | Mint 21.3 restera sur GTK3 ; migration GTK4 possible plus tard |
| Dérapage du périmètre (contrôle distant, multi-écran, thèmes) | Élevée | Moyen | Liste explicite de ce qui est hors périmètre |
| Perte du script | Faible | Élevé | Fichier `.md` réel + sauvegarde atomique |

---

## Hors périmètre (v1)

- Contrôle depuis le téléphone.
- Plusieurs bandeaux simultanés, multi-écran.
- Enregistrement audio/vidéo.
- Synchronisation avec une voix de synthèse.
- Sous-titres, traduction, reconnaissance de mots.
- Thèmes au-delà de clair/sombre.
- Version Windows ou macOS.
- Publication sur GitHub (possible plus tard ; le code restera sans dépendance copyleft).

---

## Définition de « fini »

1. Le bandeau se place au-dessus de la webcam, se redimensionne par les bords, les poignées, le clavier et la molette, sans jamais bouger sa ligne de lecture.
2. Le texte défile quand tu parles, s'arrête quand tu te tais, sans faux positif sur le clavier ni le ventilateur.
3. Le tout consomme moins de 60 Mo de RAM et 5 % de CPU en défilement.
4. Aucun téléchargement, aucune connexion réseau.
5. Un script de 10 minutes se lit d'un bout à l'autre sans intervention.
6. La géométrie et les réglages survivent à un redémarrage.

---

## Questions à trancher avant la phase 1

| # | Question | Options | Recommandation |
|---|---|---|---|
| 1 | Boîte à outils | GTK3 / tkinter | **GTK3** (44 Mo, redimensionnement natif) |
| 2 | Panneau Cinnamon | déplacer en haut / garder en bas | **Garder en bas** (décision finale : le bandeau se déplace et se redimensionne librement) |
| 3 | Ancre par défaut | 80 / 160 / 250 px du bas | **160 px**, réglable ensuite en direct |
| 4 | Capture OBS | périphérique vidéo / écran | **Périphérique vidéo** (le bandeau n'apparaît pas) |
| 5 | Licence du code | MIT / privé | **MIT**, si publication un jour |

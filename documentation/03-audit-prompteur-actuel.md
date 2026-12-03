# 03 — Audit de ton prompteur HTML actuel

Fichier analysé : l'ancien `prompteur.html` (557 lignes, HTML + CSS + JS, un seul fichier).

## 1. Ce qui marche bien

- **Un seul fichier, zéro dépendance.** Se copie, se sauvegarde, se relit dans dix ans.
- **Le parseur Markdown minimal** (`#`, `##`, `-`, `**gras**`, `*italique*`) : suffisant pour un script parlé, et lisible tel quel dans un éditeur de texte.
- **Le moteur de défilement est correct.** `requestAnimationFrame` avec normalisation du temps (`delta / 16.66`), donc la vitesse ne dépend pas du taux de rafraîchissement. C'est mieux que la plupart des prompteurs du web, qui utilisent `setInterval`.
- **La sauvegarde locale** (`localStorage`) : tu ne perds jamais ton texte en fermant l'onglet.
- **Le thème clair/sombre** par variables CSS, mémorisé.
- **Les raccourcis clavier** (espace, ↑↓, M, F, Échap) sont naturels.
- **La barre de progression** en bas, discrète.
- **Le mode miroir** avec contre-transformation des contrôles : bien vu.

## 2. Les neuf défauts, par ordre d'impact

| # | Défaut | Où | Gravité |
|---|---|---|---|
| 1 | **Plein écran imposé** : `requestFullscreen()` au démarrage, et `#prompter-screen { position: fixed; inset: 0 }` | l. 90-100, 331-334 | 🔴 Bloquant |
| 2 | **Aucune fenêtre, donc aucun redimensionnement possible** : la page est soit un onglet, soit plein écran | structure | 🔴 Bloquant |
| 3 | **Ancre de lecture au centre de l'écran** (`padding: 40vh` en haut et en bas) : l'œil lit à 360 px au-dessus du bas, donc très loin de la caméra | l. 119 | 🔴 Contraire à ton objectif |
| 4 | **Aucune détection de voix** : le texte avance à vitesse constante, il faut le mettre en pause à la main | — | 🔴 Fonction absente |
| 5 | **Reformatage forcé à chaque image** : `updateActiveLine()` fait `querySelectorAll` puis lit `offsetTop`/`offsetHeight` de **chaque ligne**, 60 fois par seconde | l. 397-425 | 🟠 Jank sur i3 avec 200+ lignes |
| 6 | **Texte non échappé** : un `<` ou un `&` dans le script casse le rendu (`parseLine` injecte la ligne brute) | l. 298-310 | 🟠 |
| 7 | **Bloqué en fin de texte** : arrivé au bout, `scrollPos` reste au maximum et « lecture » ne redémarre pas | l. 368-375 | 🟠 |
| 8 | **Aucune structure de script** : pas de sections, pas de saut, pas de compte à rebours, pas de « reprendre où j'en étais » | — | 🟡 |
| 9 | **Stockage fragile** : `localStorage` seul, perdu si tu vides les données du navigateur ; un seul script à la fois | l. 544-546 | 🟡 |

### Détail du défaut n°5 (le seul qui coûte du CPU)

À chaque image, le code parcourt toutes les lignes et lit leurs positions. Or lire `offsetTop` **force le navigateur à recalculer la mise en page**. Sur un i3-3240, avec un script de 300 lignes, cela représente un recalcul complet de la page 60 fois par seconde. C'est la cause probable des micro-saccades que tu ressens, et c'est gratuit à corriger : mesurer les positions une fois au démarrage et après chaque redimensionnement, puis faire une recherche dichotomique.

### Détail du défaut n°3 (le vrai sujet de conception)

`padding: 40vh` en haut et en bas sert à ce que la première et la dernière ligne puissent atteindre le centre. Conséquence : la ligne active est toujours **au milieu vertical de l'écran**, soit à 360 px du bas sur ta configuration. La caméra étant en bas, tu lis à 360 px, puis tu regardes l'objectif : c'est précisément l'aller-retour que tu décris.

Le nouveau prompteur doit remplacer cette ancre centrale par une **ancre basse réglable**, exprimée en distance au bord inférieur (voir `06`).

## 3. Ce qu'on garde, ce qu'on jette

| Élément | Décision | Raison |
|---|---|---|
| Fichier unique, sans build | ✅ **garder l'esprit** | Le projet restera un petit nombre de fichiers Python, sans compilation |
| Parseur Markdown minimal | ✅ garder | `#` pour les sections, c'est aussi ce que fait Mirada |
| Vitesse normalisée dans le temps | ✅ garder | Indispensable |
| Sauvegarde automatique | ✅ garder, mais **dans un fichier `.md`** | Plus robuste que `localStorage`, et éditable ailleurs |
| Thème clair/sombre | ✅ garder | Un bandeau sombre sur fond clair fatigue moins en vidéo |
| Raccourcis espace / ↑↓ / M / Échap | ✅ garder | Naturels |
| Barre de progression | 🟡 garder en option | Utile, mais à masquer en prise |
| Mode miroir | 🟡 garder, hors priorité | Tu n'as pas de vitre semi-réfléchissante |
| Boucle | ❌ jeter | Aucun usage pour une prise de vue |
| Emoji comme icônes | ❌ jeter | Dépend de la police d'emoji, illisible en petit |
| `requestFullscreen` | ❌ jeter | C'est le problème |
| `padding: 40vh` | ❌ jeter | Ancre centrale |
| `updateActiveLine` par frame | ❌ jeter | Recalcul de mise en page |
| `localStorage` seul | ❌ jeter | Fragile |

## 4. Ce que ton fichier prouve

Il prouve que **le rendu du texte n'est pas le problème**. Un prompteur, c'est un rectangle, du texte qui monte, une vitesse. Ton HTML le fait déjà en 250 lignes utiles.

Ce qui manque n'est pas du rendu, c'est **de la gestion de fenêtre** (taille, position, always-on-top, pas de décor) et **une entrée audio**. Ce sont exactement les deux choses qu'un navigateur ne sait pas faire proprement, et qu'une fenêtre native fait en quelques lignes.

C'est l'argument central du choix technique : garder ta logique de rendu, la porter dans une fenêtre native.

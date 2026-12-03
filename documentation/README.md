# Documentation — Promptux

Index des documents du projet. Le mode d'emploi utilisateur reste à la racine :
[`../README.md`](../README.md).

## Par où commencer

| Si tu veux… | Lis |
|---|---|
| reprendre le développement | [`HANDOFF.md`](HANDOFF.md) — état fonctionnel, décisions, pièges |
| voir ce qui a été fait, incrément par incrément | [`PLAN.md`](PLAN.md) |
| comprendre la genèse et les choix | 01 à 10 ci-dessous |

## État courant

- Version 1.0.0, GTK3/PyGObject, sans dépendance à installer via pip.
- **148 tests verts** : `python3 -m unittest discover -s tests` depuis la racine.
- Aucun bug connu ouvert. Les corrections de la dernière session (masquage, suivi du disque,
  bouton Bandeau, aide à l'écran) sont détaillées dans `HANDOFF.md`.

## Étude initiale (novembre 2026, archive)

Ces documents ont servi à choisir la technique et à cadrer l'interface. Ils sont conservés
comme trace des décisions ; rédigés à la deuxième personne pour la machine d'origine, leurs
valeurs et mesures peuvent avoir évolué depuis. Ils emploient le nom de travail
« Prompteur » : l'application s'appelle désormais **Promptux**.

| Fichier | Contenu |
|---|---|
| [`01-evaluation-mirada.md`](01-evaluation-mirada.md) | comparaison avec Mirada, défauts à éviter |
| [`02-audit-machine.md`](02-audit-machine.md) | audit du poste (Linux Mint 21.3, ressources) |
| [`03-audit-prompteur-actuel.md`](03-audit-prompteur-actuel.md) | ce qui marchait / manquait dans la version précédente |
| [`04-choix-technique.md`](04-choix-technique.md) | GTK3 vs Qt/PySide, consommation mémoire |
| [`05-architecture.md`](05-architecture.md) | modules, états du bandeau, cadences |
| [`06-ux-1280x720.md`](06-ux-1280x720.md) | ergonomie et dimensions pour un écran 1280 × 720 |
| [`07-audio-suivi-voix.md`](07-audio-suivi-voix.md) | RMS, seuil adaptatif, calibration |
| [`08-plan-implementation.md`](08-plan-implementation.md) | découpage initial en étapes |
| [`09-annexe-mesures.md`](09-annexe-mesures.md) | mesures de niveau, bruit, latence |
| [`10-enregistrement-obs.md`](10-enregistrement-obs.md) | capture OBS par périphérique V4L2, pas par écran |
| [`PLANIFICATION.md`](PLANIFICATION.md) | planification d'ensemble et périmètre |

## Plan courant

[`PLAN.md`](PLAN.md) liste les incréments terminés et le seul incrément encore ouvert
(fiabilité d'affichage du bandeau). [`HANDOFF.md`](HANDOFF.md) reste la référence pour
l'état réel du code.

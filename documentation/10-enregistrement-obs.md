# 10 — Enregistrer sans que le prompteur apparaisse

## 1. La contrainte, sans détour

Sur X11, **il n'existe aucun moyen standard d'exclure une fenêtre d'une capture d'écran**. Un bandeau GTK est une fenêtre comme les autres : si OBS capture le bureau, il capture le bandeau.

Les réglages du prompteur (opacité, « toujours au-dessus », forme d'entrée, type de fenêtre) ne changent rien à cela. Toute promesse contraire serait fausse.

## 2. Ce qui fonctionne : capturer la caméra, pas l'écran

C'est la configuration à utiliser, et elle est **gratuite** :

1. Dans OBS : Sources → `+` → **Périphérique de capture vidéo (V4L2)**.
2. Sélectionne la webcam :
   - `UVC Camera (046d:0825)` → `/dev/video1` (Logitech C270) ;
   - `Iriun Webcam` → `/dev/video0` (si tu utilises le téléphone).
3. **Ne pas** ajouter de source « Capture d'écran (XSHM) » ni « Capture d'écran (XComposite) ».
4. Si tu veux une scène avec un fond, un titre ou un logo, ajoute-les comme sources OBS classiques — ils n'impliquent pas la capture du bureau.

Résultat : OBS enregistre **le flux de l'objectif**. Le bandeau est sous tes yeux, mais il n'existe pas dans le fichier vidéo. En prime, OBS ne recompose pas le bureau à chaque image : c'est un gain de CPU sur un i3-3240.

### Pourquoi c'est aussi la configuration la plus cohérente avec ton usage

Tu regardes la caméra pendant que tu lis. Le bandeau est placé juste au-dessus de l'objectif. La vidéo doit donc montrer **ce que voit l'objectif** — ton visage —, pas l'écran sur lequel tu lis le texte. Capturer l'écran ajouterait le navigateur, les notifications, le panneau Cinnamon et le bandeau lui-même : du bruit inutile.

## 3. Vérification en 30 secondes

1. Lance un enregistrement de 5 secondes avec OBS en capture V4L2.
2. Relis le fichier.
3. Si le bandeau apparaît : c'est qu'une source de capture d'écran est active dans la scène. Supprime-la.

Aucun réglage du prompteur ne peut corriger une capture d'écran.

## 4. Si tu dois vraiment enregistrer l'écran

Trois solutions, par ordre de préférence :

| Solution | Efficacité | Détail |
|---|---|---|
| **Capture de fenêtre** OBS | ✅ | Capture uniquement la fenêtre cible (navigateur, présentation, application). Le bandeau, qui est une autre fenêtre, n'y figure pas |
| **Recadrage** de la capture d'écran | ✅ | Définis une région qui exclut le bas de l'écran où se trouve le bandeau. Plus simple si le bandeau est petit (preset S) |
| **`Ctrl+L` + déplacement** | ⚠️ | Verrouille le bandeau (clics traversants), puis déplace-le hors de la zone capturée. Tu ne peux plus le lire pendant la prise |

Le mode « clic-à-travers » (`Ctrl+L`) est utile quand le bandeau recouvre une fenêtre avec laquelle tu dois interagir : les clics passent vers la fenêtre en dessous. Il ne rend pas le bandeau invisible à la capture.

## 5. Ce qui a été exploré et écarté

| Piste | Pourquoi c'est écarté |
|---|---|
| Rendu dans une fenêtre « cachée à la capture » | X11 n'a pas d'attribut de ce type ; Composite capture tout ce qui est mappé |
| Rendu via `XShape` (forme d'entrée vide) | Cela rend la fenêtre **transparente aux clics**, pas à l'affichage |
| Opacité faible | Le bandeau reste visible, simplement plus pâle |
| Deuxième serveur X (Xephyr / Xvfb) | Complexe, lourd, et casse l'intégration avec la webcam |
| Détection automatique d'OBS | Pas d'API fiable pour savoir quelle source est active ; et même si on le savait, masquer le bandeau empêcherait de le lire |

## 6. Ce que le logiciel fait de son côté

- Le bandeau est au-dessus de toutes les fenêtres, y compris OBS : il reste lisible même si OBS est au premier plan.
- Le bouton `Ctrl+L` le verrouille, ce qui évite les déplacements accidentels pendant une prise.
- Le guide intégré de l'éditeur (`?`) rappelle la règle « capture la webcam, pas l'écran ».
- Aucun paramètre du prompteur ne prétend dissimuler la fenêtre à une capture d'écran : ce serait trompeur.

**Conclusion : le problème est résolu par le choix de la source OBS, pas par un réglage du prompteur.** C'est la seule réponse correcte sur X11, et c'est aussi la plus légère.

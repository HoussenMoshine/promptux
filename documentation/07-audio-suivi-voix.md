# 07 — Suivi de la voix : spécification

## 1. Principe

On ne cherche pas à savoir **ce que** tu dis, seulement **si** tu parles. C'est la décision qui rend le prompteur léger : aucun modèle, aucun apprentissage, aucun dictionnaire, aucune reconnaissance.

Un signal de parole a une énergie nettement supérieure au bruit de fond. Un seuil bien placé suffit. C'est exactement ce que fait Mirada, et c'est la bonne approche — la preuve : ça coûte 0,14 % d'un cœur.

Ce qu'on ajoute par rapport à Mirada : un **seuil qui suit le bruit ambiant en continu** (ton ventilateur n'est pas constant), une **hystérésis** (ouvrir et fermer sur deux seuils différents), et une **calibration explicite**.

## 2. Chaîne de traitement

```
arecord -D pulse -f S16_LE -r 16000 -c 1 -t raw
   │  blocs de 100 ms (1 600 échantillons, 3 200 octets)
   ▼
RMS  = sqrt(moyenne(x²) / 32768²)          ← normalisé en −1..+1
dBFS = 20·log10(RMS)                        ← −96 … 0
niveau = (dBFS + 60) / 60, borné 0..1       ← échelle linéaire en dB
   ▼
lissage : montée immédiate, descente 0,15   ← évite le clignotement de la jauge
   ▼
bruit de fond = percentile 20 sur 10 s      ← suit le ventilateur, ignore la voix
   ▼
seuil_ouvre = max(seuil_réglé, bruit + 10 dB)
seuil_ferme = seuil_ouvre − 4 dB
   ▼
parle = (niveau ≥ seuil_ouvre) → vrai
        (niveau < seuil_ferme depuis 450 ms) → faux
```

Équivalences utiles, l'échelle étant linéaire en décibels :

| Niveau 0..1 | dBFS | Interprétation |
|---|---|---|
| 0,00 | −60 | silence |
| 0,17 | −50 | bruit de fond mesuré via PulseAudio |
| 0,33 | −40 | bruit de fond mesuré sur la C270 en ALSA direct |
| 0,45 | −33 | seuil par défaut de Mirada (sensibilité 55) |
| 0,55 | −27 | seuil recommandé chez toi |
| 0,70 | −18 | parole normale à 40 cm |
| 0,90 | −6 | parole forte, micro proche |

## 3. Paramètres

| Paramètre | Défaut | Plage | Rôle |
|---|---|---|---|
| Fréquence d'échantillonnage | 16 000 Hz | 8 000 / 16 000 | 16 kHz : RMS plus stable sur les consonnes |
| Taille de bloc | 100 ms | 50 → 250 ms | Compromis réactivité / stabilité |
| Maintien (`hold`) | **450 ms** | 200 → 900 ms | Ne pas couper entre deux mots |
| Marge au-dessus du bruit | **+10 dB** | +6 → +18 dB | Plus le micro est bon, plus on peut descendre |
| Hystérésis | **−4 dB** | −2 → −8 dB | Empêche l'oscillation autour du seuil |
| Fenêtre du bruit | 10 s | 3 → 30 s | Durée d'observation du bruit ambiant |
| Percentile du bruit | 20 | 10 → 50 | Ignore les pics (toux, clic) |
| Descente de la jauge | 0,15 | 0,05 → 0,4 | Vitesse de retour au repos |
| Mode « rattrapage » | désactivé | — | Après une pause, reprendre à 1,2× pendant 0,6 s |
| Pause au survol | désactivé | — | À laisser désactivé : la souris traîne parfois sur le bandeau |

## 4. Calibration

Deux niveaux, complémentaires :

**Automatique, en continu.** Le percentile 20 sur 10 s suffit dans 90 % des cas : il trouve le plancher de bruit même si le ventilateur monte, sans jamais confondre la voix avec du bruit (la voix occupe rarement plus de 80 % du temps).

**Manuelle, sur demande.** Un bouton « Calibrer 3 s de silence » dans les réglages :

1. mesure 3 s de niveaux ;
2. prend le **percentile 90** (ignore un clic isolé) ;
3. propose un seuil = bruit + 10 dB ;
4. affiche le bruit mesuré et le seuil proposé ;
5. avertit si le bruit dépasse −30 dBFS : « trop de bruit ambiant pour un suivi fiable ».

La calibration manuelle **ne remplace pas** le suivi continu : elle fixe un point de départ, le suivi adaptatif prend le relais.

## 5. Mesures sur ta machine

| Source | Bruit mesuré | Seuil recommandé | Verdict |
|---|---|---|---|
| C270 en ALSA direct (`plughw:1,0`) | −40 dBFS | −30 dBFS (niveau 0,50) | Utilisable, marge de 10 dB : le gain micro est poussé |
| Carte mère (`plughw:0,0`) | −65 dBFS | inutilisable | Micro absent ou coupé : signal quasi nul |
| Défaut PulseAudio | −50 dBFS | −40 dBFS (niveau 0,33) | Le meilleur des trois : PulseAudio applique son propre gain |

**Conséquence pratique :** utiliser le chemin PulseAudio (`-D pulse` + `PULSE_SOURCE=<nom de la source>`), pas l'accès ALSA direct. C'est plus propre chez toi de 10 dB, et cela permet de choisir la source par son nom lisible plutôt que par un numéro de carte.

Vérification préalable à faire une fois, micro branché, dans une pièce silencieuse :

```
pactl list short sources            # lister les sources disponibles
arecord -D pulse -f S16_LE -r 16000 -c 1 -t raw | ...   # écouter le niveau
```

Si le bruit de la C270 reste au-dessus de −35 dBFS, deux gestes utiles avant tout réglage logiciel :

1. baisser le gain d'entrée dans `pavucontrol` (onglet Enregistrement) ;
2. éloigner la webcam du ventilateur du boîtier — sur une tour de 2012, il souffle fort et la C270 est souvent posée dessus.

## 6. Latence perçue

| Étape | Délai |
|---|---|
| Tampon PulseAudio | 40–80 ms |
| Bloc d'analyse | 100 ms |
| Détection + premier déplacement | ~150 ms |
| Arrêt après le dernier mot | 450–550 ms |

Le démarrage à 150 ms est imperceptible. L'arrêt à 500 ms est **volontaire** : un arrêt instantané donnerait l'impression que le prompteur « claque » à chaque respiration. C'est aussi ce qui évite les micro-arrêts entre deux mots.

Si l'arrêt te paraît trop lent, descendre le maintien à 350 ms. En dessous de 300 ms, les coupures entre mots deviennent visibles.

## 7. Coût mesuré

| Poste | Mesure |
|---|---|
| Calcul du RMS en Python pur (sans numpy) | **0,14 % d'un cœur** (5,8 s d'audio pour 0,008 s de CPU) |
| Processus `arecord` | ~0,2 % d'un cœur |
| Total | **< 0,5 %** |

À 16 kHz avec des blocs de 100 ms, on double le nombre de blocs par seconde par rapport à la mesure (8 kHz / 200 ms), soit environ 0,3 % pour le calcul. Toujours négligeable.

C'est ce chiffre qui justifie de se passer de `numpy` et de `sounddevice` : deux dépendances, ~30 Mo de RAM au premier import, pour un gain nul sur 1 600 échantillons.

## 8. Cas limites et parades

| Cas | Symptôme | Parade |
|---|---|---|
| Micro débranché en cours de prise | `arecord` se termine, plus aucun niveau | Surveiller la fin du tube ; passer en état `panne`, afficher un message, proposer le défilement à vitesse fixe |
| Source suspendue par PulseAudio | Les 200 premières ms sont à zéro après une reprise | Garder le flux ouvert en permanence (ne jamais fermer `arecord` entre deux prises) |
| Clavier mécanique | Pics brefs | Blocs de 100 ms + seuil à +10 dB : un clic dure 10 ms, il ne pèse presque rien dans une moyenne de 100 ms |
| Ventilateur qui monte | Le texte part tout seul | Seuil adaptatif (percentile 20 sur 10 s) |
| Toux, éternuement | Saut de 2–3 lignes | Maintien court + hystérésis ; ne pas chercher à corriger, c'est rare |
| Musique ou télévision | Le texte défile en continu | Rien à faire logiciellement : casque ou pièce calme |
| Silence total (pièce traitée) | Aucun bruit de fond à mesurer | Plancher forcé à −55 dBFS minimum, sinon le seuil descend trop bas |
| Parole très douce | Le texte ne démarre pas | Mode « sensible » : marge à +6 dB, maintien à 350 ms |

## 9. Ce qu'on ne fait pas

- **Reconnaissance vocale** (Vosk, Whisper, pocketsphinx) : 50 Mo à 1 Go, CPU important, et sans objet ici.
- **VAD neuronal** (WebRTC VAD, Silero) : quelques Mo et un peu de CPU pour un gain marginal sur un usage où le seuil suffit.
- **Détection de mots-clés** pour sauter des sections à la voix : séduisant, mais fragile, et cela réintroduit un modèle.
- **Compression, débruitage, égalisation** : le RMS est insensible à ces traitements pour notre usage.

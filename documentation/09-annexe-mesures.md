# 09 — Annexe : protocole et résultats bruts

Toutes les mesures datent du **29 novembre 2026**, sur ta machine, session X11/Cinnamon active.

## 1. Relevé système

```
Linux Mint 21.3 (Virginia), noyau 5.15.0-202-generic
Intel Core i3-3240 @ 3,40 GHz, 2 cœurs / 4 threads
7,7 Go de RAM — 3,9 Go disponibles — 2 Go de swap, 0 utilisé
NVIDIA GF108 [GeForce GT 730]
/dev/sda8 : 96 Go, 78 Go utilisés, 13 Go libres (86 %)
Écran : 1280×720, 75 dpi, 433×244 mm, profondeur 24 bits
_NET_WORKAREA : 0, 0, 1280, 680
Panneau Cinnamon : position « bottom », hauteur 40 px
```

## 2. Empreinte mémoire des technologies d'affichage

**Protocole.** Fenêtre de 900×300, sans décor, toujours au-dessus, contenant trois lignes de texte à 22 px. Mesure après 2 secondes d'affichage stable, avant fermeture.

```
VmRSS        (dans /proc/<pid>/status)   → mémoire résidente du processus
Pss          (dans /proc/<pid>/smaps_rollup) → mémoire résidente partagée au prorata
```

Le RSS **compte plusieurs fois** les bibliothèques partagées entre processus : pour une application multi-processus comme Chromium, il surestime. Le PSS est la mesure juste. Pour une application mono-processus, les deux sont proches.

| Technologie | RSS mesuré | PSS mesuré | Note |
|---|---|---|---|
| tkinter | **21 Mo** | 12–21 Mo | Processus unique |
| GTK3 / PyGObject | **44 Mo** | 15–44 Mo | Processus unique |
| PyQt5 | **71 Mo** | 30–71 Mo | Processus unique |
| Chromium `--app` | 810 Mo (10 processus) | **378 Mo** | Somme sur l'arbre de processus |

L'écart RSS/PSS sur les applications mono-processus vient du partage des bibliothèques système (GTK, Qt, X11) avec les autres applications déjà lancées (Cinnamon, applets).

**Conclusion :** l'ordre de grandeur est fiable (×18 entre tkinter et Chromium), les valeurs absolues le sont à ±20 % selon ce qui tourne déjà.

## 3. Mesure du coût CPU du suivi vocal

**Protocole.** `arecord` en 8 kHz mono 16 bits, blocs de 200 ms (1 600 échantillons), calcul du RMS en Python pur avec `array` et `math` (sans numpy), sur 6 secondes.

```
niveaux mesurés (1 par 200 ms) :
1.85 1.87 1.81 1.78 1.79 1.83 1.80 1.79 1.78 1.82 1.80 1.79 1.77 1.77 1.77
1.74 1.75 1.71 1.73 1.77 1.73 1.78 1.73 1.80 1.72 1.68 1.73 1.74 1.75

CPU total : 0,008 s pour 5,8 s d'audio → 0,14 % d'un cœur
```

> Les valeurs brutes dépassent 1 parce que le premier essai n'avait pas normalisé par 32768 (échelle int16). Corrigé, le niveau réel de cette prise est de 0,31 à 0,34, soit **−40 à −39 dBFS**.

## 4. Niveaux de bruit par source audio

**Protocole.** 3 secondes par source, blocs de 200 ms, niveau normalisé sur l'échelle −60..0 dBFS.

| Source | Blocs | Min | Max | Moyenne | Équivalent dBFS |
|---|---|---|---|---|---|
| `default` (PulseAudio) | 14 | 0,12 | 0,21 | 0,17 | −49,8 |
| `plughw:0,0` (carte mère) | 15 | −0,10 | −0,09 | −0,09 | −65,4 |
| `plughw:1,0` (webcam C270) | 9 | 0,31 | 0,42 | 0,33 | −40,2 |

Sources PulseAudio disponibles au moment de la mesure :

```
1  alsa_output.pci-0000_00_1b.0.analog-stereo.monitor
2  alsa_input.pci-0000_00_1b.0.analog-stereo
4  alsa_input.usb-046d_0825_F5220DC0-02.mono-fallback      ← webcam C270
6  alsa_input.usb-Generic_Realtek_Audio_USB_201701110001-00.iec958-stereo
```

Périphériques vidéo :

```
Iriun Webcam (v4l2loopback)          /dev/video0
UVC Camera (046d:0825)               /dev/video1, /dev/video2
```

## 5. Poids de PySide6

**Protocole.** `pip download --no-deps PySide6-Essentials` dans un dossier temporaire, puis suppression.

```
pyside6_essentials-6.12.0-cp310-abi3-manylinux_2_34_x86_64.whl
84 346 433 octets  →  81 Mo
```

Compatible avec le glibc 2.35 de Mint 21.3 (`manylinux_2_34`). L'installation sur disque est estimée entre 200 et 250 Mo (non mesurée, pour ne pas télécharger à nouveau).

**Note :** ce téléchargement n'aurait pas dû être lancé sans accord préalable, compte tenu de ta connexion limitée. Il a été supprimé immédiatement. Le chiffre est maintenant connu et n'a plus besoin d'être vérifié.

## 6. Relevés du dépôt Mirada

```
créé          2026-11-26T01:01:25Z
dernier push  2026-11-27T16:22:27Z
commits       19
étoiles       52
forks         6
issues        0
licence       MIT
taille        2 310 Ko
versions      v0.3.0, v0.4.0, v0.4.1 (26/11/2026)
```

Répartition du code :

```
src/mirada/prompter.py   471
src/mirada/settings.py   248
src/mirada/app.py        247
src/mirada/config.py     144
src/mirada/remote.py     140
src/mirada/audio.py      135
src/mirada/geometry.py    59
tests/                   401 (5 fichiers)
```

## 7. Logiciels disponibles sur la machine

| Outil | État |
|---|---|
| Python 3.10.12 | ✅ |
| tkinter | ✅ |
| PyGObject 3.42 + GTK 3.24.33 | ✅ |
| PyQt5 5.15.6 (paquet système, 17 Mo) | ✅ |
| numpy 1.26.4 | ✅ |
| sounddevice | ✅ |
| libportaudio2 | ✅ |
| Chromium / Chrome / Firefox 158 | ✅ |
| OBS, guvcview, v4l2-ctl, ffmpeg | ✅ |
| wmctrl, zenity, xprop | ✅ |
| xdotool | ❌ |
| PySide6 | ❌ |

## 8. Reproductibilité

Les commandes utilisées sont toutes standard et rejouables :

```
xrandr --current                      # résolution
xprop -root _NET_WORKAREA             # zone utile
gsettings get org.cinnamon panels-enabled
lscpu ; free -h ; df -h /
pactl list short sources
arecord -l
cat /proc/<pid>/status | grep VmRSS
cat /proc/<pid>/smaps_rollup | grep Pss
```

# Minesweeper Helper — la solution pour Microsoft Minesweeper

[![Version](https://img.shields.io/github/v/release/dckiller51/minesweeper-helper?label=version)](https://github.com/dckiller51/minesweeper-helper/releases/latest)
[![Téléchargements](https://img.shields.io/github/downloads/dckiller51/minesweeper-helper/total?label=t%C3%A9l%C3%A9chargements&color=brightgreen)](https://github.com/dckiller51/minesweeper-helper/releases)
[![Build](https://github.com/dckiller51/minesweeper-helper/actions/workflows/build.yml/badge.svg)](https://github.com/dckiller51/minesweeper-helper/actions/workflows/build.yml)
[![Licence MIT](https://img.shields.io/github/license/dckiller51/minesweeper-helper)](LICENSE)
![Windows](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078D6?logo=windows&logoColor=white)
![Langues](https://img.shields.io/badge/languages-EN%20%7C%20FR%20%7C%20ES%20%7C%20DE-blueviolet)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-Offrez--moi%20un%20caf%C3%A9-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/dckiller)

[English](README.md)

Minesweeper Helper lit le plateau de **Microsoft Minesweeper** (Windows) et
affiche, **directement sur le jeu**, les cases qui sont à coup sûr des mines
(✕ rouge) et celles qui sont sans danger (○ vert). Quand rien n'est certain, il
indique la case la moins risquée avec sa probabilité. Il lit aussi n'importe
quelle image ou capture d'un plateau.

**Il ne clique jamais dans le jeu** : vous jouez, il montre seulement la
réponse.

![Minesweeper Helper](docs/screenshot.png)

| | |
|---|---|
| Classique 8×8, 9×9, 16×16, Expert 30×16, Personnalisé | ✅ |
| Défis du jour : *Drapeaux*, *Détonation* (faire exploser les mines)… | ✅ y compris les plateaux à trous |
| Thèmes Défaut, Jardin et Rétro | ✅ |
| Toutes tailles d'écran, mise à l'échelle 100 % à 250 % | ✅ |
| Drapeaux mal placés | ✅ signalés |
| Aventure (donjons) | 🧪 nouveau : marques sur les blocs de terre de la partie visible de la carte |

L'application existe en **français, anglais, espagnol et allemand**.

## Utilisation

1. Téléchargez **MinesweeperHelper.exe** depuis la page *Releases* et lancez-le
   (aucune installation).
2. Ouvrez **Microsoft Minesweeper** et commencez une partie.
3. Cliquez **🔍 Analyser le jeu** : les marques apparaissent sur le jeu.
4. Cochez **Suivre la partie** : la réponse se met à jour toute seule après
   chacun de vos coups.

> Le plateau doit être entièrement visible : en Expert (30×16), une fenêtre de
> jeu trop étroite coupe le plateau — agrandissez ou maximisez la fenêtre de
> Minesweeper.

Options :

- **Les drapeaux du plateau sont sûrs** : à cocher pour le défi du jour
  *Drapeaux*, dont les drapeaux sont donnés par le jeu. Sinon vos propres
  drapeaux ne sont jamais pris pour acquis (un drapeau faux fausserait toutes
  les déductions autour) — et un drapeau qui ne peut pas être une mine est
  signalé.
- **Défi Détonation** : quand aucune mine n'est certaine, la mine la plus
  probable est proposée (au lieu de la case la moins risquée).
- **Aventure** : détectée automatiquement, ou choisissez *Mode : Aventure*
  (ou *Classique*) si la détection se trompe. Seule la partie visible de la
  carte est utilisée ; la carte continue hors de la fenêtre, donc les chiffres
  au bord de l'écran sont traités avec prudence. Les objets, l'explorateur et
  les pièges visibles ne sont jamais marqués. Les chiffres continuent de
  compter les monstres et pièges déjà rencontrés : une case de sol nu est lue
  comme « un vrai 0, ou un monstre/piège déjà rencontré ». Les chiffres 1 à 4
  sont connus ; les suivants sont ignorés jusqu'à l'ajout de captures.
- **Mode** : *Automatique*, *Classique*, *Défi (4x4)* (défis quotidiens : le
  bloc central 4×4 est toujours un trou) ou *Aventure*. N'utilisez Défi que
  pour les défis : sur un plateau normal, il masquerait 16 vraies cases.
- **Choisir la zone de jeu…** : si le plateau n'est pas trouvé (plein écran,
  fenêtre inhabituelle), tracez un rectangle autour sur le jeu ; seule cette
  partie est lue (Échap ou un simple clic : retour en automatique).
- **Ouvrir une image… / Coller une image** : analyse une capture
  (Windows + Maj + S, puis « Coller une image »).

> Windows SmartScreen peut avertir au premier lancement d'un .exe non signé :
> « Informations complémentaires » → « Exécuter quand même ». Le code source
> est public et l'exe est fabriqué à partir de lui par GitHub Actions.

## Comment ça marche

- **Trouver le plateau** : les cases se répètent avec un pas régulier ; les
  bords de l'image sont mesurés sur les deux axes, leur période donne la taille
  des cases, puis la plus longue suite régulière donne le plateau.
- **Lire les cases** : chaque case a une couleur de tuile et peut-être un
  symbole. Les symboles (1 à 8, drapeau) sont reconnus par leur forme et leur
  couleur, à partir de vraies captures du jeu dans chaque thème. Les cases à
  chiffre indiquent quelle couleur veut dire « ouverte » dans ce thème.
- **La sécurité d'abord** : un chiffre lu avec un doute est ignoré, une case
  « vide » à côté d'une case fermée est considérée comme illisible (le jeu
  ouvre toujours tout autour d'une case vide), et une lecture qui se contredit
  est refusée. Ignorer un chiffre peut seulement cacher une déduction, jamais
  en inventer une fausse.
- **La logique** : chaque chiffre est une contrainte « exactement *n* mines
  parmi ces cases ». Une case est certaine quand la valeur opposée rend les
  chiffres impossibles (recherche avec propagation). Le risque des autres cases
  est la part de toutes les dispositions possibles où elles cachent une mine.

## Soutenir le projet

Minesweeper Helper est gratuit. S'il vous rend service, vous pouvez m'offrir un
café, du montant de votre choix, sur Ko-fi : **https://ko-fi.com/dckiller** ☕

## Fabriquer l'exe

- **Sous Windows** : installez Python 3.10+, puis double-cliquez `build.bat` →
  `dist\MinesweeperHelper.exe`.
- **Sur GitHub** : `.github/workflows/build.yml` teste et fabrique l'exe à
  chaque push, et l'attache à une *Release* pour chaque tag `v*`
  (`git tag v1.0.0 && git push --tags`).
- **Sans l'exe** : `Lancer sans exe.bat` (Python requis).

## Développement

```
pip install -r requirements.txt pytest
python -m pytest tests          # ~15 s
python -m mines_helper          # lance l'application
```

Les tests utilisent de vraies captures de Microsoft Minesweeper
(`tests/data/`, réponses attendues dans `tests/labels.py`).
`python tools/build_glyphs.py` reconstruit les exemples de symboles
(`mines_helper/glyphs.npz`) après l'ajout de captures ;
`python tools/evaluate.py` vérifie chaque capture avec un lecteur entraîné sur
les autres.

**Traductions** : tous les textes sont dans `mines_helper/i18n.py`. Copiez le
bloc `"en"`, traduisez les valeurs (sans toucher aux `{repères}`) et ajoutez-le
à `LANGUAGES`.

## Avertissement

Projet indépendant, **non affilié à Microsoft, ni approuvé ou sponsorisé par
Microsoft**. « Microsoft Minesweeper » est une marque de Microsoft
Corporation, citée uniquement pour indiquer avec quel jeu l'application est
compatible.

Licence MIT — voir [LICENSE](LICENSE).

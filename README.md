# Circuits séquentiels : bascules et compteurs, exercices corrigés

Code de la vidéo **Circuits séquentiels : bascules et compteurs** de la chaîne
[IT Skills Maker](https://www.youtube.com/@ItSkillsMaker), playlist « Architecture des ordinateurs : cours et exercices
corrigés ».
Vidéo : https://youtu.be/gWL5KLx3vJM

La vidéo sur les portes logiques et les circuits combinatoires :
[SkillMakers/portes-logiques](https://github.com/SkillMakers/portes-logiques).

Un simulateur pas à pas, en Python pur. Chaque porte et chaque bascule a un délai d'un pas : c'est ce délai qui fait
apparaître, comme dans un vrai circuit, l'état interdit de la bascule RS et les états transitoires d'un compteur
asynchrone. Le programme trace les chronogrammes en texte (‾ pour 1, _ pour 0).

## Lancer

Python 3.11 ou plus, aucune dépendance.

```
python demo.py           # les huit exercices de la vidéo, et le bilan asynchrone contre synchrone
python -m unittest -v    # les 23 tests
```

Les sorties obtenues pour la vidéo sont dans `preuves/` : `demo.txt` (Python 3.15.1) et `tests.txt` (23 tests verts
sous 3.15.1 et 3.11).

## Les exercices

| | Énoncé | Résultat du programme |
|---|---|---|
| 1 | Suivre le chronogramme d'une bascule RS en NOR | mise à 1, mémorisation, mise à 0 ; S = R = 1 : Q = Q barre = 0 ; relâchés ensemble : oscillation |
| 2 | Verrou D contre bascule D, mêmes signaux | 2 impulsions en sortie du verrou, 1 pour la bascule |
| 3 | Établir la table de la bascule JK | Q+ = J·Q̄ + K̄·Q, vrai sur les 8 lignes |
| 4 | Tracer Q d'une JK à front descendant | 1, 1, 0, 1, 0, 1 |
| 5 | Compteur asynchrone modulo 8 | 6 états transitoires par tour ; un détecteur de zéro s'allume 3 fois au lieu d'une |
| 6 | Compteur asynchrone modulo 10 par remise à zéro | affiche 1010 pendant 2 pas avant de revenir à 0 |
| 7 | Compteur synchrone modulo 8 | aucun état transitoire |
| 8 | Compteur synchrone modulo 10, méthode des tables | J1 = Q0·Q̄3, K1 = Q0, J2 = K2 = Q0·Q1, J3 = Q0·Q1·Q2, K3 = Q0 ; les états 10 à 15 reviennent dans le cycle |

## Limite du modèle

Tous les composants ont le même délai, un pas. Dans un vrai circuit, les délais diffèrent d'une porte à l'autre : là
où le simulateur oscille sans fin (S et R relâchés ensemble), un vrai circuit finit dans un état imprévisible.

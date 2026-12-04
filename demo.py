"""Les exercices de la video « Circuits sequentiels : bascules et compteurs », executes pour de vrai.

    python demo.py
"""
import sys

from sequentiel import (Circuit, INIT_VERROU, ajouter_detecteur_zero, binaire, bascule_rs, bits_de, chronogramme,
                        compter, compteur_asynchrone, compteur_synchrone, compteur_synchrone_mod10, duree_etat,
                        etats_stables, fronts_montants, horloge, init_compteur, signal, suite_etats, transitoires, verrou_d)

sys.stdout.reconfigure(encoding="utf-8")


def titre(t):
    print("\n" + "=" * 72 + "\n" + t + "\n" + "=" * 72)


def suite_txt(suite, n, debut=0, fin=None):
    return " -> ".join(binaire(v, n) for t, v in suite if t >= debut and (fin is None or t < fin))


# ---------------------------------------------------------------------------------------------------------------
titre("Exercice 1 - la bascule RS en portes NOR")
c = bascule_rs()
S = signal([(0, 3), (1, 4), (0, 4), (0, 4), (1, 4), (0, 11)])
R = signal([(0, 3), (0, 4), (0, 4), (1, 4), (1, 4), (0, 11)])
tr = c.simuler({"S": S, "R": R}, len(S), init={"Q": 0, "Qb": 1})
print(chronogramme(tr, ["S", "R", "Q", "Qb"], noms={"Qb": "Q barre"}))
print("  pas  3 : S = 1          -> Q =", tr[6]["Q"], " (mise a 1)")
print("  pas  7 : S = R = 0      -> Q =", tr[10]["Q"], " (memorisation)")
print("  pas 11 : R = 1          -> Q =", tr[14]["Q"], " (mise a 0)")
print("  pas 15 : S = R = 1      -> Q =", tr[18]["Q"], ", Q barre =", tr[18]["Qb"], " (etat interdit : Q = Q barre)")
apres = [tr[t]["Q"] for t in range(19, len(S))]
print("  pas 19 : S et R relaches ensemble -> Q =", "".join(map(str, apres)), " (oscille, ne se stabilise pas)")
# Relacher R avant S : la bascule tombe dans un etat net.
S2 = signal([(1, 6), (1, 4), (0, 10)])
R2 = signal([(1, 6), (0, 4), (0, 10)])
tr2 = c.simuler({"S": S2, "R": R2}, len(S2), init={"Q": 0, "Qb": 1})
print("  variante : R relache avant S -> Q =", tr2[-1]["Q"], ", Q barre =", tr2[-1]["Qb"], " (etat net, Q = 1)")

# ---------------------------------------------------------------------------------------------------------------
titre("Exercice 2 - verrou D (transparent) contre bascule D (front montant)")
c = verrou_d()
c.bascule("D", "E", d="D", front="montant", nom="F")
duree = 48
H = horloge(16, duree, depart=0)             # fronts montants aux pas 8, 24, 40
# D change toujours au moins 5 pas avant que H retombe : le verrou a le temps de se stabiliser (temps d'etablissement).
D = signal([(0, 9), (1, 2), (0, 7), (1, 2), (0, 2), (1, 14), (0, 12)])
tr = c.simuler({"D": D, "E": H}, duree, init=INIT_VERROU)
print(chronogramme(tr, ["E", "D", "Q", "F"], noms={"E": "H", "Q": "Q verrou", "F": "Q bascule"}))
print("  fronts montants de H aux pas :", fronts_montants(tr, "E"))
print("  le verrou recopie D tant que H = 1 ; la bascule ne lit D qu'au front montant")
imp_verrou = len(fronts_montants(tr, "Q"))
imp_bascule = len(fronts_montants(tr, "F"))
print(f"  impulsions en sortie : verrou {imp_verrou}, bascule {imp_bascule}")
# Variante : D retombe 2 pas seulement avant que H redescende (pas 14, H retombe au pas 16).
c = verrou_d()
D2 = signal([(0, 9), (1, 5), (0, 18)])
tr2 = c.simuler({"D": D2, "E": horloge(16, 32, depart=0)}, 32, init=INIT_VERROU)
print("  variante : D retombe au pas 14, H au pas 16 -> Q verrou =", "".join(str(tr2[t]["Q"]) for t in range(10, 32)),
      "(pas 10 a 31 : oscille avant de se fixer)")

# ---------------------------------------------------------------------------------------------------------------
titre("Exercice 3 - la bascule JK : table de transition, mesuree")
print("  Q  J K | Q+   effet")
effets = {(0, 0): "maintien", (0, 1): "mise a 0", (1, 0): "mise a 1", (1, 1): "basculement"}
fausses = 0
for q in (0, 1):
    for j in (0, 1):
        for k in (0, 1):
            c = Circuit("H", "J", "K")
            c.bascule("JK", "H", j="J", k="K", front="descendant", nom="Q")
            tr = c.simuler({"H": signal([(1, 2), (0, 3)]), "J": [j] * 5, "K": [k] * 5}, 5, init={"Q": q})
            qp = tr[-1]["Q"]
            fausses += qp != ((j & (1 - q)) | ((1 - k) & q))
            print(f"  {q}  {j} {k} |  {qp}   {effets[(j, k)]}")
print(f"  Q+ = J.Q barre + K barre.Q : vrai sur les 8 lignes ({fausses} fausse(s))")

# ---------------------------------------------------------------------------------------------------------------
titre("Exercice 4 - chronogramme d'une bascule JK (front descendant)")
periodes = [(1, 0), (0, 0), (1, 1), (1, 1), (0, 1), (1, 1)]
duree = 8 * len(periodes) + 4
H = horloge(8, duree, depart=1)              # fronts descendants aux pas 4, 12, 20, ...
J = [periodes[min(t // 8, len(periodes) - 1)][0] for t in range(duree)]
K = [periodes[min(t // 8, len(periodes) - 1)][1] for t in range(duree)]
c = Circuit("H", "J", "K")
c.bascule("JK", "H", j="J", k="K", front="descendant", nom="Q")
tr = c.simuler({"H": H, "J": J, "K": K}, duree)
print(chronogramme(tr, ["H", "J", "K", "Q"]))
fronts = [t for t in range(1, duree) if H[t - 1] == 1 and H[t] == 0]
print("  front |  J K | Q apres")
for i, t in enumerate(fronts[:len(periodes)]):
    print(f"   {i + 1:>2}   |  {J[t]} {K[t]} |   {tr[t + 1]['Q']}   ({effets[(J[t], K[t])]})")

# ---------------------------------------------------------------------------------------------------------------
titre("Exercice 5 - compteur asynchrone modulo 8 (3 bascules JK, J = K = 1)")
c = compteur_asynchrone(3)
ajouter_detecteur_zero(c, 3)
tr, suite = compter(c, 3, 9)
print("  suite affichee :", suite_txt(suite, 3))
tra = transitoires(tr, bits_de(3))
print("  etats transitoires (pas, affiche, alors qu'on attend la suite de) :")
for t, v, att in tra:
    print(f"    pas {t:>3} : {binaire(v, 3)} ({v}) pendant {duree_etat(tr, bits_de(3), t)} pas, entre {att} et {(att + 1) % 8}")
justes = [v for _, v in etats_stables(tr, bits_de(3))]
zeros_vrais = sum(1 for a, b in zip(justes, justes[1:]) if a != 0 and b == 0)
print(f"  detecteur de zero Z = NOR(Q2, Q1, Q0) : {len(fronts_montants(tr, 'Z'))} impulsions, pour {zeros_vrais} vrai passage a zero (de 7 a 0)")
print(chronogramme(tr, ["H", "Q0", "Q1", "Q2", "Z"], debut=20, fin=64))

# ---------------------------------------------------------------------------------------------------------------
titre("Exercice 6 - compteur asynchrone modulo 10 par remise a zero (NAND sur Q3 et Q1)")
c = compteur_asynchrone(4, modulo=10)
tr, suite = compter(c, 4, 11)
print("  suite affichee :", suite_txt(suite, 4))
for t, v, att in transitoires(tr, bits_de(4)):
    print(f"    pas {t:>3} : {binaire(v, 4)} ({v}) pendant {duree_etat(tr, bits_de(4), t)} pas, entre {att} et {(att + 1) % 10}")
print("  passage de 9 a 0 :", suite_txt(suite, 4, debut=137, fin=160))

# ---------------------------------------------------------------------------------------------------------------
titre("Exercice 7 - compteur synchrone modulo 8 (J0 = K0 = 1, J1 = K1 = Q0, J2 = K2 = Q0.Q1)")
c = compteur_synchrone(3)
ajouter_detecteur_zero(c, 3)
tr, suite = compter(c, 3, 9)
print("  suite affichee :", suite_txt(suite, 3))
print("  etats transitoires :", len(transitoires(tr, bits_de(3))))
print(f"  detecteur de zero : {len(fronts_montants(tr, 'Z'))} impulsion(s)")
print(chronogramme(tr, ["H", "Q0", "Q1", "Q2", "Z"], debut=20, fin=64))

# ---------------------------------------------------------------------------------------------------------------
titre("Exercice 8 - compteur synchrone modulo 10 : la methode des tables")
print("  table d'excitation de la JK : 0->0 : J=0 K=X | 0->1 : J=1 K=X | 1->0 : J=X K=1 | 1->1 : J=X K=0")
exc = {(0, 0): ("0", "X"), (0, 1): ("1", "X"), (1, 0): ("X", "1"), (1, 1): ("X", "0")}
print("  etat  suivant |  J3 K3  J2 K2  J1 K1  J0 K0")
for v in range(10):
    s = (v + 1) % 10
    cases = []
    for i in (3, 2, 1, 0):
        j, k = exc[((v >> i) & 1, (s >> i) & 1)]
        cases.append(f"{j}  {k} ")
    print(f"  {binaire(v, 4)}  {binaire(s, 4)}  |  " + "  ".join(cases))
print("  equations (Karnaugh, etats 10 a 15 en X) : J0=K0=1 ; J1=Q0.Q3barre, K1=Q0 ; J2=K2=Q0.Q1 ; J3=Q0.Q1.Q2, K3=Q0")
tr, suite = compter(compteur_synchrone_mod10(), 4, 11)
print("  suite affichee :", suite_txt(suite, 4))
print("  etats transitoires :", len(transitoires(tr, bits_de(4))))
print("  et si le compteur demarre dans un etat inutilise (parasite a la mise sous tension) :")
for v in range(10, 16):
    _, s = compter(compteur_synchrone_mod10(), 4, 4, init=init_compteur(v, 4))
    print(f"    {v:>2} -> " + " -> ".join(str(x) for _, x in s[1:]))

# ---------------------------------------------------------------------------------------------------------------
titre("Bilan - asynchrone contre synchrone : combien de pas apres le front d'horloge ?")
print("  bits | asynchrone, pire passage 0111..1 -> 1000..0 | synchrone, meme passage | synchrone, chaine de portes ET (0111..10 -> 0111..11)")


def stable_apres(tr, front):
    """Le dernier pas ou un signal du circuit (hors horloge) change, compte depuis le front."""
    return max(t for t in range(front + 1, len(tr)) if any(tr[t][x] != tr[t - 1][x] for x in tr[t] if x != "H")) - front


for n in (4, 8, 16):
    periode = 2 * (n + 4)
    front = periode // 2                     # le front descendant qui lance le passage
    v = 2 ** (n - 1) - 1
    res = []
    for fab in (compteur_asynchrone, compteur_synchrone):
        tr, suite = compter(fab(n), n, 1, periode=periode, init=init_compteur(v, n))
        fin = [t for t, x in suite if x == v + 1][0]
        res.append((len(suite) - 2, fin - front))
    # Le pire cas de la chaine de ET : Q0 passe a 1 alors que tous les autres bits (sauf le fort) valent deja 1.
    tr, _ = compter(compteur_synchrone(n), n, 1, periode=periode, init=init_compteur(v - 1, n))
    chaine = stable_apres(tr, front)
    print(f"  {n:>4} | {res[0][0]:>2} etats transitoires, sorties justes apres {res[0][1]:>2} pas"
          f" | {res[1][0]} etat transitoire, {res[1][1]} pas | entrees J/K stables apres {chaine:>2} pas")

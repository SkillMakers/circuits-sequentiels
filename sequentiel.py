"""Circuits sequentiels : un simulateur pas a pas, qui verifie chaque exercice de la video.

Un circuit sequentiel a une memoire : sa sortie depend de ses entrees ET de ce qu'il valait juste avant. Le
programme le fait donc avancer dans le temps, pas par pas. A chaque pas, chaque porte et chaque bascule recalcule
sa sortie a partir des valeurs du pas precedent : tout composant a un delai d'un pas. C'est ce delai qui fait
apparaitre, comme dans un vrai circuit, les etats transitoires d'un compteur asynchrone.

    python demo.py           # les exercices de la video
    python -m unittest -v    # les tests
"""

OPERATIONS = {
    "NON": lambda xs: 1 - xs[0],
    "ET": lambda xs: int(all(xs)),
    "OU": lambda xs: int(any(xs)),
    "NAND": lambda xs: 1 - int(all(xs)),
    "NOR": lambda xs: 1 - int(any(xs)),
    "XOR": lambda xs: sum(xs) % 2,
}

FRONTS = ("montant", "descendant")


class Circuit:
    """Un circuit sequentiel : des entrees, des portes et des bascules.

    Contrairement a un circuit combinatoire, une porte peut lire un signal pose APRES elle : c'est ce rebouclage
    qui fabrique la memoire (deux portes NOR croisees font une bascule RS). Les sources sont donc verifiees au
    moment de simuler, quand tout le circuit est pose.

    Une bascule « nom » fournit deux signaux : « nom » (Q) et « n » + « nom » (Q barre).
    """

    def __init__(self, *entrees):
        if len(set(entrees)) != len(entrees):
            raise ValueError(f"entree en double : {entrees}")
        self.entrees = list(entrees)
        self.portes = {}      # nom -> (type, [sources])
        self.bascules = {}    # nom -> description
        self._noms = set(self.entrees) | {"0", "1"}

    def _nouveau(self, *noms):
        """Reserve des noms de signaux : tous libres, ou aucun n'est enregistre."""
        for nom in noms:
            if not nom or nom in self._noms or noms.count(nom) > 1:
                raise ValueError(f"nom deja pris ou vide : {nom!r}")
        self._noms.update(noms)

    def porte(self, type_, *sources, nom):
        """Ajoute une porte nommee et rend son nom."""
        if type_ not in OPERATIONS:
            raise ValueError(f"porte inconnue : {type_}")
        if (len(sources) != 1) if type_ == "NON" else (len(sources) < 2):
            raise ValueError(f"nombre d'entrees invalide pour {type_} : {len(sources)}")
        self._nouveau(nom)
        self.portes[nom] = (type_, list(sources))
        return nom

    def bascule(self, type_, horloge, *, nom, d=None, j=None, k=None, front="montant", raz=None):
        """Ajoute une bascule D ou JK declenchee sur un front, avec une remise a zero asynchrone active a 0.

        La remise a zero (raz) agit sans attendre l'horloge : c'est elle qui ramene un compteur asynchrone
        modulo 10 a zero. Rend le couple (Q, Q barre).
        """
        if front not in FRONTS:
            raise ValueError(f"front inconnu : {front}")
        if type_ == "D":
            if d is None or j is not None or k is not None:
                raise ValueError("une bascule D a une entree d, et pas de j ni de k")
        elif type_ == "JK":
            if j is None or k is None or d is not None:
                raise ValueError("une bascule JK a une entree j et une entree k, et pas de d")
        else:
            raise ValueError(f"bascule inconnue : {type_}")
        self._nouveau(nom, "n" + nom)
        self.bascules[nom] = dict(type=type_, horloge=horloge, d=d, j=j, k=k, front=front, raz=raz)
        return nom, "n" + nom

    def _sources(self):
        for type_, sources in self.portes.values():
            yield from sources
        for b in self.bascules.values():
            yield from (s for s in (b["horloge"], b["d"], b["j"], b["k"], b["raz"]) if s is not None)

    def simuler(self, stimuli, duree, init=None):
        """Fait tourner le circuit pendant `duree` pas et rend la trace : une liste d'etats (dict signal -> bit).

        `stimuli` donne, pour chaque entree, la liste de ses valeurs pas par pas. `init` fixe la valeur de
        depart de portes ou de bascules (une bascule part sinon de 0, et Q barre = 1). Les portes absentes de
        `init` partent de la valeur que donnent leurs entrees : un detecteur branche sur un compteur a zero
        part donc a 1, sans fausse impulsion au premier pas.
        """
        if duree < 1:
            raise ValueError(f"duree invalide : {duree}")
        for s in self._sources():
            if s not in self._noms:
                raise ValueError(f"signal inconnu : {s}")
        for e in self.entrees:
            if e not in stimuli or len(stimuli[e]) < duree:
                raise ValueError(f"il manque des valeurs pour l'entree {e}")
        init = dict(init or {})
        for s in init:
            if s not in self.portes and s not in self.bascules:
                raise ValueError(f"init sur un signal qui n'est ni une porte ni une bascule : {s}")
        etat = {"0": 0, "1": 1}
        etat.update({e: stimuli[e][0] for e in self.entrees})
        for b in self.bascules:
            etat[b] = init.get(b, 0)
            etat["n" + b] = 1 - etat[b]
        etat.update({p: init.get(p, 0) for p in self.portes})
        # Les portes libres se calent sur leurs entrees. Une boucle sans valeur fixee (une RS sans init) peut ne
        # jamais se stabiliser : on s'arrete apres autant de passes qu'il y a de portes.
        libres = [p for p in self.portes if p not in init]
        for _ in range(len(libres)):
            calc = {p: OPERATIONS[self.portes[p][0]]([etat[s] for s in self.portes[p][1]]) for p in libres}
            if all(etat[p] == v for p, v in calc.items()):
                break
            etat.update(calc)
        trace = [etat]
        for t in range(1, duree):
            avant = trace[-2] if len(trace) > 1 else trace[-1]
            cur = trace[-1]
            nouv = {"0": 0, "1": 1}
            nouv.update({e: stimuli[e][t] for e in self.entrees})
            for p, (type_, sources) in self.portes.items():
                nouv[p] = OPERATIONS[type_]([cur[s] for s in sources])
            for nom, b in self.bascules.items():
                q = cur[nom]
                h0, h1 = avant[b["horloge"]], cur[b["horloge"]]
                front = (h0, h1) == ((0, 1) if b["front"] == "montant" else (1, 0))
                if b["raz"] is not None and cur[b["raz"]] == 0:
                    q = 0
                elif front and b["type"] == "D":
                    q = cur[b["d"]]
                elif front:
                    jj, kk = cur[b["j"]], cur[b["k"]]
                    q = (jj & (1 - q)) | ((1 - kk) & q)      # Q+ = J.Qbarre + Kbarre.Q
                nouv[nom] = q
                nouv["n" + nom] = 1 - q
            trace.append(nouv)
        return trace


# --- Signaux d'entree et lecture de la trace ------------------------------------------------------------------

def horloge(periode, duree, depart=0):
    """Un signal carre : `periode` pas par cycle, moitie a `depart`, moitie a l'oppose."""
    if periode < 2:
        raise ValueError(f"periode trop courte pour faire un front : {periode}")
    return [depart if (t % periode) < periode // 2 else 1 - depart for t in range(duree)]


def signal(segments):
    """Construit une entree a partir de segments (valeur, nombre de pas) : [(0, 4), (1, 6)]."""
    out = []
    for v, n in segments:
        out += [v] * n
    return out


def valeur(etat, bits):
    """Lit un nombre : `bits` va du poids fort au poids faible (Q3, Q2, Q1, Q0)."""
    n = 0
    for b in bits:
        n = 2 * n + etat[b]
    return n


def suite_etats(trace, bits, debut=0):
    """Les etats successifs du compteur, sans repetition : [(pas, valeur), ...]."""
    out = []
    for t in range(debut, len(trace)):
        v = valeur(trace[t], bits)
        if not out or out[-1][1] != v:
            out.append((t, v))
    return out


def fronts_montants(trace, sig, debut=0):
    """Les pas ou `sig` passe de 0 a 1."""
    return [t for t in range(max(debut, 1), len(trace)) if trace[t - 1][sig] == 0 and trace[t][sig] == 1]


def chronogramme(trace, signaux, debut=0, fin=None, pas=1, noms=None):
    """Le chronogramme en texte : ‾ pour 1, _ pour 0, un caractere tous les `pas` pas."""
    fin = len(trace) if fin is None else fin
    noms = noms or {}
    largeur = max(len(noms.get(s, s)) for s in signaux)
    lignes = []
    for s in signaux:
        bits = "".join("‾" if trace[t][s] else "_" for t in range(debut, fin, pas))
        lignes.append(f"{noms.get(s, s):>{largeur}} {bits}")
    return "\n".join(lignes)


def binaire(v, n):
    return format(v, f"0{n}b")


# --- Les circuits de la video ---------------------------------------------------------------------------------

def bascule_rs():
    """Deux portes NOR croisees : Q = NOR(R, Qbarre), Qbarre = NOR(S, Q)."""
    c = Circuit("S", "R")
    c.porte("NOR", "R", "Qb", nom="Q")
    c.porte("NOR", "S", "Q", nom="Qb")
    return c


def verrou_d():
    """Le verrou D : une bascule RS en NAND, commandee par D et une entree de validation E (4 NAND et 1 NON)."""
    c = Circuit("D", "E")
    c.porte("NON", "D", nom="Db")
    c.porte("NAND", "D", "E", nom="s")
    c.porte("NAND", "Db", "E", nom="r")
    c.porte("NAND", "s", "Qb", nom="Q")
    c.porte("NAND", "r", "Q", nom="Qb")
    return c


INIT_VERROU = {"Db": 1, "s": 1, "r": 1, "Q": 0, "Qb": 1}


def compteur_asynchrone(n, modulo=None):
    """n bascules JK a J = K = 1, front descendant : chacune est cadencee par la sortie de la precedente.

    Pour un modulo plus petit que 2^n, une porte NAND detecte la valeur `modulo` et remet tout a zero, sans
    attendre l'horloge. Les sorties s'appellent Q0 (poids faible) a Q(n-1).
    """
    c = Circuit("H")
    raz = None
    if modulo is not None:
        if not 0 < modulo < 2 ** n:
            raise ValueError(f"modulo impossible sur {n} bits : {modulo}")
        uns = [f"Q{i}" for i in range(n) if (modulo >> i) & 1]
        raz = c.porte("NAND", *uns, nom="RAZ") if len(uns) > 1 else c.porte("NON", *uns, nom="RAZ")
    horl = "H"
    for i in range(n):
        c.bascule("JK", horl, j="1", k="1", front="descendant", raz=raz, nom=f"Q{i}")
        horl = f"Q{i}"
    return c


def compteur_synchrone(n):
    """n bascules JK sur la meme horloge : Q(i) bascule quand tous les bits de poids plus faible valent 1.

    J0 = K0 = 1, J1 = K1 = Q0, J2 = K2 = Q0.Q1, ... (une porte ET par etage, a partir du troisieme).
    """
    c = Circuit("H")
    jk = "1"
    for i in range(n):
        c.bascule("JK", "H", j=jk, k=jk, front="descendant", nom=f"Q{i}")
        if i == 0:
            jk = "Q0"
        elif i < n - 1:          # le dernier etage ne commande personne
            jk = c.porte("ET", jk, f"Q{i}", nom=f"T{i + 1}")
    return c


def compteur_synchrone_mod10():
    """Le compteur synchrone modulo 10 de l'exercice, equations tirees de la table de transition de la JK.

    J0 = K0 = 1 ; J1 = Q0.Q3barre, K1 = Q0 ; J2 = K2 = Q0.Q1 ; J3 = Q0.Q1.Q2, K3 = Q0.
    """
    c = Circuit("H")
    c.porte("ET", "Q0", "nQ3", nom="J1")
    c.porte("ET", "Q0", "Q1", nom="T2")
    c.porte("ET", "Q0", "Q1", "Q2", nom="J3")
    c.bascule("JK", "H", j="1", k="1", front="descendant", nom="Q0")
    c.bascule("JK", "H", j="J1", k="Q0", front="descendant", nom="Q1")
    c.bascule("JK", "H", j="T2", k="T2", front="descendant", nom="Q2")
    c.bascule("JK", "H", j="J3", k="Q0", front="descendant", nom="Q3")
    return c


def ajouter_detecteur_zero(c, n):
    """Une porte NOR sur toutes les sorties : Z vaut 1 quand le compteur affiche zero (une LED, par exemple)."""
    if n == 1:
        return c.porte("NON", "Q0", nom="Z")
    return c.porte("NOR", *[f"Q{i}" for i in range(n)], nom="Z")


def bits_de(n):
    return [f"Q{i}" for i in reversed(range(n))]


def init_compteur(v, n):
    """Valeur de depart d'un compteur : chaque bascule Qi recoit son bit."""
    return {f"Q{i}": (v >> i) & 1 for i in range(n)}


def compter(c, n, cycles, periode=16, init=None):
    """Fait tourner un compteur sur `cycles` periodes d'horloge. Rend (trace, suite des etats)."""
    duree = cycles * periode + periode // 2
    trace = c.simuler({"H": horloge(periode, duree, depart=1)}, duree, init=init)
    return trace, suite_etats(trace, bits_de(n))


def etats_stables(trace, bits, horloge="H"):
    """Les valeurs lues juste avant chaque front descendant de l'horloge, et a la fin : les valeurs justes."""
    pas = [t for t in range(1, len(trace)) if trace[t - 1][horloge] == 1 and trace[t][horloge] == 0]
    return [(t, valeur(trace[t], bits)) for t in pas + [len(trace) - 1]]


def transitoires(trace, bits, horloge="H"):
    """Les etats affiches un instant seulement : [(pas, valeur, derniere valeur juste avant lui), ...].

    Une valeur est juste si elle tient jusqu'au front d'horloge suivant ; les autres sont transitoires. On ne
    compare pas a la suite attendue 0, 1, 2 : un etat parasite qui vaut par hasard la valeur suivante serait
    pris pour la vraie.
    """
    suite = suite_etats(trace, bits)
    lus = [t for t, _ in etats_stables(trace, bits, horloge)]
    out = []
    juste = None
    for i, (t, v) in enumerate(suite):
        fin = suite[i + 1][0] if i + 1 < len(suite) else len(trace)
        if any(t <= s < fin for s in lus):
            juste = v
        else:
            out.append((t, v, juste))
    return out


def duree_etat(trace, bits, t):
    """Combien de pas un etat reste affiche a partir du pas t."""
    v = valeur(trace[t], bits)
    d = 0
    while t + d < len(trace) and valeur(trace[t + d], bits) == v:
        d += 1
    return d

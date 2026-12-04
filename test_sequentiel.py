"""Tests : chaque resultat cite dans la video est verifie ici.

    python -m unittest -v
"""
import unittest

from sequentiel import (Circuit, INIT_VERROU, ajouter_detecteur_zero, bascule_rs, bits_de, compter,
                        compteur_asynchrone, compteur_synchrone, compteur_synchrone_mod10, etats_stables,
                        fronts_montants, horloge, init_compteur, signal, transitoires, verrou_d)


def jk_une_fois(q, j, k):
    """Une bascule JK partant de q, un seul front descendant : rend Q apres le front."""
    c = Circuit("H", "J", "K")
    c.bascule("JK", "H", j="J", k="K", front="descendant", nom="Q")
    tr = c.simuler({"H": signal([(1, 2), (0, 3)]), "J": [j] * 5, "K": [k] * 5}, 5, init={"Q": q})
    return tr[-1]["Q"]


class TestCircuit(unittest.TestCase):

    def test_un_signal_inconnu_est_refuse_a_la_simulation(self):
        """Le rebouclage est permis, mais une faute de frappe dans une source est detectee avant de simuler."""
        # GIVEN
        c = Circuit("A")
        c.porte("NON", "B", nom="X")
        # WHEN / THEN
        with self.assertRaises(ValueError):
            c.simuler({"A": [0, 0]}, 2)

    def test_une_bascule_d_sans_entree_d_est_refusee(self):
        """Une bascule mal cablee leve une erreur au lieu de fausser le chronogramme."""
        # GIVEN
        c = Circuit("H")
        # WHEN / THEN
        with self.assertRaises(ValueError):
            c.bascule("D", "H", j="1", k="1", nom="Q")

    def test_il_faut_une_valeur_par_pas_pour_chaque_entree(self):
        """Un stimulus trop court est refuse : sinon la fin du chronogramme serait inventee."""
        # GIVEN
        c = bascule_rs()
        # WHEN / THEN
        with self.assertRaises(ValueError):
            c.simuler({"S": [0, 1], "R": [0]}, 2)

    def test_un_nom_de_bascule_deja_pris_ne_laisse_rien_a_moitie_enregistre(self):
        """Si Q barre est deja pris, Q n'est pas reserve non plus : le circuit reste coherent."""
        # GIVEN
        c = Circuit("H")
        c.porte("NON", "H", nom="nQ")
        # WHEN
        with self.assertRaises(ValueError):
            c.bascule("D", "H", d="H", nom="Q")
        # THEN : Q est encore libre
        c.porte("NON", "H", nom="Q")
        self.assertEqual(c.simuler({"H": [0, 0]}, 2)[-1]["Q"], 1)

    def test_les_parametres_absurdes_sont_refuses(self):
        """Une porte ET sans entree, une simulation de 0 pas, une horloge sans front : erreur au lieu d'un resultat faux."""
        # GIVEN
        c = Circuit("A")
        # WHEN / THEN
        with self.assertRaises(ValueError):
            c.porte("ET", "A", nom="X")
        with self.assertRaises(ValueError):
            c.simuler({"A": []}, 0)
        with self.assertRaises(ValueError):
            horloge(1, 10)


class TestBasculeRS(unittest.TestCase):

    def setUp(self):
        self.c = bascule_rs()

    def test_mise_a_1_puis_memorisation_puis_mise_a_0(self):
        """S met Q a 1, Q reste a 1 quand S retombe, R le remet a 0."""
        # GIVEN
        S = signal([(1, 4), (0, 4), (0, 4)])
        R = signal([(0, 4), (0, 4), (1, 4)])
        # WHEN
        tr = self.c.simuler({"S": S, "R": R}, 12, init={"Q": 0, "Qb": 1})
        # THEN
        self.assertEqual((tr[3]["Q"], tr[7]["Q"], tr[11]["Q"]), (1, 1, 0))

    def test_etat_interdit_q_egale_q_barre(self):
        """S = R = 1 force les deux sorties a 0 : Q barre n'est plus l'inverse de Q."""
        # GIVEN
        S = R = [1] * 6
        # WHEN
        tr = self.c.simuler({"S": S, "R": R}, 6, init={"Q": 0, "Qb": 1})
        # THEN
        self.assertEqual((tr[-1]["Q"], tr[-1]["Qb"]), (0, 0))

    def test_relacher_s_et_r_ensemble_fait_osciller(self):
        """Depuis l'etat interdit, relacher S et R au meme instant : Q change a chaque pas, sans fin."""
        # GIVEN
        S = R = signal([(1, 4), (0, 20)])
        # WHEN
        tr = self.c.simuler({"S": S, "R": R}, 24, init={"Q": 0, "Qb": 1})
        # THEN
        qs = [tr[t]["Q"] for t in range(6, 24)]
        self.assertTrue(all(a != b for a, b in zip(qs, qs[1:])))

    def test_relacher_r_avant_s_donne_un_etat_net(self):
        """Si R retombe avant S, la bascule finit a Q = 1 et Q barre = 0."""
        # GIVEN
        S = signal([(1, 10), (0, 10)])
        R = signal([(1, 6), (0, 14)])
        # WHEN
        tr = self.c.simuler({"S": S, "R": R}, 20, init={"Q": 0, "Qb": 1})
        # THEN
        self.assertEqual((tr[-1]["Q"], tr[-1]["Qb"]), (1, 0))


class TestVerrouEtBasculeD(unittest.TestCase):

    def test_le_verrou_recopie_une_impulsion_que_la_bascule_ignore(self):
        """Une impulsion de D pendant que H vaut 1 traverse le verrou ; la bascule D ne lit D qu'au front montant."""
        # GIVEN : les signaux de l'exercice 2
        c = verrou_d()
        c.bascule("D", "E", d="D", front="montant", nom="F")
        H = horloge(16, 48, depart=0)
        D = signal([(0, 9), (1, 2), (0, 7), (1, 2), (0, 2), (1, 14), (0, 12)])
        # WHEN
        tr = c.simuler({"D": D, "E": H}, 48, init=INIT_VERROU)
        # THEN
        self.assertEqual(len(fronts_montants(tr, "Q")), 2)
        self.assertEqual(len(fronts_montants(tr, "F")), 1)
        self.assertEqual(tr[-1]["Q"], 0)
        self.assertEqual(tr[-1]["F"], 0)

    def test_d_qui_change_trop_pres_de_la_fermeture_fait_osciller_le_verrou(self):
        """D retombe 2 pas avant que H redescende : le verrou n'a pas le temps de se stabiliser, Q oscille."""
        # GIVEN
        c = verrou_d()
        D = signal([(0, 9), (1, 5), (0, 18)])
        # WHEN
        tr = c.simuler({"D": D, "E": horloge(16, 32, depart=0)}, 32, init=INIT_VERROU)
        # THEN
        qs = [tr[t]["Q"] for t in range(16, 26)]
        self.assertGreaterEqual(sum(a != b for a, b in zip(qs, qs[1:])), 6)

    def test_le_verrou_ignore_d_quand_h_vaut_0(self):
        """H a 0 : le verrou garde sa valeur, meme si D change."""
        # GIVEN : H retombe au pas 6, D retombe au pas 10 puis remonte au pas 14, pendant que H vaut 0
        c = verrou_d()
        E = signal([(1, 6), (0, 14)])
        D = signal([(1, 10), (0, 4), (1, 6)])
        # WHEN
        tr = c.simuler({"D": D, "E": E}, 20, init=INIT_VERROU)
        # THEN : Q vaut 1 avant que H retombe, et ne bouge plus ensuite
        self.assertEqual([tr[t]["Q"] for t in range(5, 20)], [1] * 15)


class TestBasculeJK(unittest.TestCase):

    def test_la_table_de_la_jk_suit_l_equation(self):
        """Sur les 8 lignes : Q+ = J.Q barre + K barre.Q (maintien, mise a 0, mise a 1, basculement)."""
        # GIVEN : chaque combinaison de Q, J et K
        for q in (0, 1):
            for j in (0, 1):
                for k in (0, 1):
                    with self.subTest(q=q, j=j, k=k):
                        # WHEN
                        qp = jk_une_fois(q, j, k)
                        # THEN
                        self.assertEqual(qp, (j & (1 - q)) | ((1 - k) & q))

    def test_rien_ne_change_sans_front(self):
        """Sans front descendant, J = K = 1 ne fait rien : la bascule attend l'horloge."""
        # GIVEN
        c = Circuit("H")
        c.bascule("JK", "H", j="1", k="1", front="descendant", nom="Q")
        # WHEN
        tr = c.simuler({"H": [0] * 10}, 10)
        # THEN
        self.assertEqual([e["Q"] for e in tr], [0] * 10)


class TestCompteurs(unittest.TestCase):

    def test_asynchrone_modulo_8_passe_par_6_etats_transitoires(self):
        """Sur un cycle, le compteur asynchrone affiche 6 valeurs fausses ; de 3 a 4, il passe par 2 puis 0."""
        # GIVEN
        c = compteur_asynchrone(3)
        # WHEN
        tr, _ = compter(c, 3, 9)
        tra = transitoires(tr, bits_de(3))
        # THEN
        self.assertEqual(len(tra), 6)
        self.assertEqual([v for _, v, att in tra if att == 3], [2, 0])

    def test_le_detecteur_de_zero_s_allume_3_fois_au_lieu_d_une(self):
        """NOR(Q2, Q1, Q0) sur le compteur asynchrone : 3 impulsions sur un cycle, une seule sur le synchrone."""
        # GIVEN
        a = compteur_asynchrone(3)
        s = compteur_synchrone(3)
        ajouter_detecteur_zero(a, 3)
        ajouter_detecteur_zero(s, 3)
        # WHEN
        tra, _ = compter(a, 3, 9)
        trs, _ = compter(s, 3, 9)
        # THEN
        self.assertEqual(len(fronts_montants(tra, "Z")), 3)
        self.assertEqual(len(fronts_montants(trs, "Z")), 1)

    def test_asynchrone_modulo_10_affiche_10_pendant_2_pas(self):
        """La remise a zero n'agit qu'apres avoir vu 1010 : le compteur affiche dix, brievement."""
        # GIVEN
        c = compteur_asynchrone(4, modulo=10)
        # WHEN
        tr, suite = compter(c, 4, 11)
        # THEN
        valeurs = [v for _, v in suite]
        i = valeurs.index(9)
        self.assertEqual(valeurs[i:i + 4], [9, 8, 10, 0])
        t10 = [t for t, v in suite if v == 10][0]
        t0 = [t for t, v in suite if t > t10][0]
        self.assertEqual(t0 - t10, 2)

    def test_les_compteurs_synchrones_n_ont_aucun_etat_transitoire(self):
        """Modulo 8 et modulo 10 synchrones : la suite affichee est exactement 0, 1, 2, ... et rien d'autre."""
        for fab, n, m in ((lambda: compteur_synchrone(3), 3, 8), (compteur_synchrone_mod10, 4, 10)):
            with self.subTest(modulo=m):
                # GIVEN
                c = fab()
                # WHEN
                _, suite = compter(c, n, m + 2)
                # THEN
                self.assertEqual([v for _, v in suite], [i % m for i in range(m + 3)])  # m + 2 fronts : m + 3 valeurs

    def test_le_modulo_10_synchrone_revient_toujours_dans_le_cycle(self):
        """Depuis 10 a 15 (etats inutilises), le compteur retombe dans le cycle en un ou deux fronts."""
        for v in range(10, 16):
            with self.subTest(depart=v):
                # GIVEN
                c = compteur_synchrone_mod10()
                # WHEN
                _, suite = compter(c, 4, 3, init=init_compteur(v, 4))
                # THEN
                self.assertLess(suite[-1][1], 10)

    def test_asynchrone_n_bits_n_moins_1_etats_transitoires(self):
        """Sur le pire passage (0111...1 vers 1000...0), n - 1 etats transitoires et n pas de retard."""
        for n in (4, 8, 16):
            with self.subTest(bits=n):
                # GIVEN
                periode = 2 * (n + 4)
                v = 2 ** (n - 1) - 1
                # WHEN
                _, suite = compter(compteur_asynchrone(n), n, 1, periode=periode, init=init_compteur(v, n))
                # THEN
                self.assertEqual(len(suite) - 2, n - 1)
                self.assertEqual(suite[-1][0] - periode // 2, n)

    def test_un_modulo_impossible_est_refuse(self):
        """Modulo 20 sur 4 bits n'a pas de sens : erreur au lieu d'un compteur faux."""
        # GIVEN : 4 bits comptent au plus jusqu'a 15
        bits, modulo = 4, 20
        # WHEN / THEN
        with self.assertRaises(ValueError):
            compteur_asynchrone(bits, modulo=modulo)

    def test_un_compteur_qui_part_d_une_valeur_quelconque_continue_de_compter(self):
        """Le modulo 10 asynchrone lance a 5 passe par 6, 7, 8, 9 puis 0 : la remise a zero ne part pas au demarrage."""
        # GIVEN
        c = compteur_asynchrone(4, modulo=10)
        # WHEN
        tr, _ = compter(c, 4, 6, init=init_compteur(5, 4))
        # THEN
        justes = [v for _, v in etats_stables(tr, bits_de(4))]
        self.assertEqual(justes, [5, 6, 7, 8, 9, 0, 1])

    def test_un_etat_parasite_egal_a_la_valeur_suivante_reste_un_transitoire(self):
        """Modulo 4 asynchrone sur 3 bits : de 3, il affiche un instant 2, 0, puis 4 avant que la remise a zero agisse.

        Le 0 de passage vaut la valeur attendue apres 3, mais ce n'est pas le vrai 0 : seul compte ce qui tient
        jusqu'au front suivant.
        """
        # GIVEN
        c = compteur_asynchrone(3, modulo=4)
        # WHEN
        tr, _ = compter(c, 3, 5)
        # THEN
        justes = [v for _, v in etats_stables(tr, bits_de(3))]
        self.assertEqual(justes, [0, 1, 2, 3, 0, 1])
        self.assertEqual([(v, att) for _, v, att in transitoires(tr, bits_de(3))], [(0, 1), (2, 3), (0, 3), (4, 3)])


if __name__ == "__main__":
    unittest.main()

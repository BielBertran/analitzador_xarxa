"""Proves de CalculadorMetriques (RF4): estadístiques, jitter, pèrdua i avisos."""

import unittest
from datetime import datetime, timedelta

from xarxa.metriques import MIN_MESURES_FIABLES, CalculadorMetriques
from xarxa.model import Mesura

INICI = datetime(2026, 12, 1, 18, 0, 0)


def crear_mesures(latencies, desti="8.8.8.8"):
    """Crea una mesura per segon. None vol dir paquet perdut."""
    return [Mesura(INICI + timedelta(seconds=i), desti, valor) for i, valor in enumerate(latencies)]


class ProvesEstadistiques(unittest.TestCase):
    def setUp(self):
        self.calculador = CalculadorMetriques()

    def test_mitjana_minim_maxim_i_desviacio(self):
        m = self.calculador.calcular(crear_mesures([10, 20, 30, 40]))
        self.assertEqual((m.enviats, m.rebuts), (4, 4))
        self.assertAlmostEqual(m.mitjana, 25.0)
        self.assertEqual((m.minim, m.maxim), (10, 40))
        # Desviació mostral: sqrt(500 / 3) = 12.9099...
        self.assertAlmostEqual(m.desviacio, 12.9099, places=4)

    def test_perdua_amb_paquets_perduts(self):
        m = self.calculador.calcular(crear_mesures([20, None, 22, None]))
        self.assertEqual((m.enviats, m.rebuts), (4, 2))
        self.assertAlmostEqual(m.perdua_pct, 50.0)
        self.assertAlmostEqual(m.mitjana, 21.0)  # només amb els rebuts

    def test_sense_perdua(self):
        m = self.calculador.calcular(crear_mesures([20, 21, 22]))
        self.assertEqual(m.perdua_pct, 0.0)

    def test_tots_els_paquets_perduts(self):
        m = self.calculador.calcular(crear_mesures([None, None, None]))
        self.assertEqual(m.rebuts, 0)
        self.assertEqual(m.perdua_pct, 100.0)
        self.assertIsNone(m.mitjana)
        self.assertIsNone(m.desviacio)
        self.assertIsNone(m.jitter)

    def test_un_sol_paquet_rebut(self):
        m = self.calculador.calcular(crear_mesures([15, None]))
        self.assertEqual(m.mitjana, 15)
        self.assertIsNone(m.desviacio)  # cal m >= 2
        self.assertIsNone(m.jitter)

    def test_llista_buida_dona_error(self):
        with self.assertRaises(ValueError):
            self.calculador.calcular([])

    def test_a_dict_arrodoneix_a_dos_decimals(self):
        dades = self.calculador.calcular(crear_mesures([10, 20, 30, 40])).a_dict()
        self.assertEqual(dades["desviacio_ms"], 12.91)
        self.assertEqual(dades["perdua_pct"], 0.0)


class ProvesJitter(unittest.TestCase):
    def test_exemple_del_L2(self):
        self.assertEqual(CalculadorMetriques.jitter([10, 20, 10]), 10)

    def test_els_paquets_perduts_se_salten(self):
        # Es compara 10 amb 20 (el perdut no compta) i 20 amb 10.
        m = CalculadorMetriques().calcular(crear_mesures([10, None, 20, 10]))
        self.assertEqual(m.jitter, 10)

    def test_menys_de_dos_valors_no_es_pot_calcular(self):
        self.assertIsNone(CalculadorMetriques.jitter([]))
        self.assertIsNone(CalculadorMetriques.jitter([12]))

    def test_latencia_constant_te_jitter_zero(self):
        self.assertEqual(CalculadorMetriques.jitter([20, 20, 20]), 0)

    def test_jitter_i_desviacio_mesuren_coses_diferents(self):
        # Una pujada lenta i constant: el jitter és petit, però la desviació creix.
        m = CalculadorMetriques().calcular(crear_mesures([10, 11, 12, 13, 14, 15]))
        self.assertAlmostEqual(m.jitter, 1.0)
        self.assertGreater(m.desviacio, m.jitter)


class ProvesAvisos(unittest.TestCase):
    def setUp(self):
        self.calculador = CalculadorMetriques()

    def avisos(self, latencies):
        return self.calculador.avisos(self.calculador.calcular(crear_mesures(latencies)))

    def test_avis_si_hi_ha_poques_mesures(self):
        avisos = self.avisos([20] * 10)
        self.assertEqual(len(avisos), 1)
        self.assertIn("poc fiable", avisos[0])

    def test_sense_avisos_amb_prou_mesures(self):
        self.assertEqual(self.avisos([20] * MIN_MESURES_FIABLES), [])

    def test_avis_si_no_arriba_cap_paquet(self):
        avisos = self.avisos([None] * MIN_MESURES_FIABLES)
        self.assertTrue(any("tallafoc" in avis for avis in avisos))

    def test_avis_si_nomes_arriba_un_paquet(self):
        avisos = self.avisos([20] + [None] * MIN_MESURES_FIABLES)
        self.assertTrue(any("n/d" in avis for avis in avisos))


if __name__ == "__main__":
    unittest.main()

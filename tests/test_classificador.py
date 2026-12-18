"""Proves del Classificador (RF5 i RF10): nivells, valors al límit i fitxer de llindars."""

import json
import tempfile
import unittest
from pathlib import Path

from xarxa.classificador import Classificador, ErrorConfiguracio
from xarxa.model import Metriques

ARREL = Path(__file__).resolve().parent.parent
LLINDARS = {
    "global": {
        "latencia": [50, 100, 200],
        "jitter": [10, 20, 40],
        "perdua": [0.5, 1, 3],
    }
}


def metriques(latencia=20.0, jitter=2.0, perdua=0.0):
    return Metriques(
        enviats=100, rebuts=100, mitjana=latencia, minim=latencia, maxim=latencia,
        desviacio=1.0, jitter=jitter, perdua_pct=perdua,
    )


class ProvesNivells(unittest.TestCase):
    def setUp(self):
        self.classificador = Classificador(LLINDARS)

    def test_valor_just_al_limit_es_excel_lent(self):
        self.assertEqual(self.classificador.nivell_global(metriques(latencia=50)), ("EXCEL·LENT", []))

    def test_valor_just_per_sobre_del_limit_baixa_de_nivell(self):
        self.assertEqual(self.classificador.nivell_global(metriques(latencia=50.1)), ("BO", ["latencia"]))

    def test_tots_els_nivells_de_latencia(self):
        casos = [(100, "BO"), (100.1, "ACCEPTABLE"), (200, "ACCEPTABLE"), (200.1, "DOLENT")]
        for valor, esperat in casos:
            with self.subTest(latencia=valor):
                nivell, _ = self.classificador.nivell_global(metriques(latencia=valor))
                self.assertEqual(nivell, esperat)

    def test_el_nivell_global_es_el_de_la_pitjor_metrica(self):
        # latència excel·lent, jitter bo, pèrdua acceptable -> ACCEPTABLE per la pèrdua
        resultat = self.classificador.nivell_global(metriques(latencia=20, jitter=15, perdua=2))
        self.assertEqual(resultat, ("ACCEPTABLE", ["perdua"]))

    def test_diverses_metriques_poden_limitar(self):
        resultat = self.classificador.nivell_global(metriques(latencia=150, jitter=30, perdua=0))
        self.assertEqual(resultat, ("ACCEPTABLE", ["latencia", "jitter"]))

    def test_les_metriques_no_disponibles_no_compten(self):
        resultat = self.classificador.nivell_global(metriques(latencia=20, jitter=None, perdua=0))
        self.assertEqual(resultat, ("EXCEL·LENT", []))

    def test_sense_paquets_rebuts_es_dolent_per_perdua(self):
        resultat = self.classificador.nivell_global(metriques(latencia=None, jitter=None, perdua=100))
        self.assertEqual(resultat, ("DOLENT", ["perdua"]))


class ProvesFitxerLlindars(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.carpeta = Path(carpeta.name)

    def escriure(self, contingut):
        ruta = self.carpeta / "llindars.json"
        ruta.write_text(contingut, encoding="utf-8")
        return str(ruta)

    def test_carrega_els_llindars_del_projecte(self):
        classificador = Classificador.des_de_fitxer(ARREL / "config" / "llindars.json")
        self.assertEqual(classificador.llindars["global"]["latencia"], [50, 100, 200])

    def test_fitxer_inexistent(self):
        with self.assertRaises(ErrorConfiguracio):
            Classificador.des_de_fitxer(str(self.carpeta / "no_existeix.json"))

    def test_json_incorrecte(self):
        with self.assertRaises(ErrorConfiguracio):
            Classificador.des_de_fitxer(self.escriure("{ això no és JSON"))

    def test_falta_una_metrica(self):
        incomplet = json.dumps({"global": {"latencia": [50, 100, 200], "jitter": [10, 20, 40]}})
        with self.assertRaises(ErrorConfiguracio):
            Classificador.des_de_fitxer(self.escriure(incomplet))

    def test_llindars_desordenats(self):
        dades = json.loads(json.dumps(LLINDARS))
        dades["global"]["latencia"] = [100, 50, 200]
        with self.assertRaises(ErrorConfiguracio):
            Classificador(dades)

    def test_llindars_no_numerics(self):
        dades = json.loads(json.dumps(LLINDARS))
        dades["global"]["perdua"] = ["a", "b", "c"]
        with self.assertRaises(ErrorConfiguracio):
            Classificador(dades)


if __name__ == "__main__":
    unittest.main()

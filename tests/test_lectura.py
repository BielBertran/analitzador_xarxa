"""Proves de LectorCSV (RF1 i RF3): lectura, validació i errors controlats."""

import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from xarxa.lectura import ErrorLectura, FontMesures, LectorCSV, agrupar_per_desti
from xarxa.model import Mesura

CAPCALERA = "timestamp,desti,latencia_ms\n"


class ProvesLectorCSV(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.carpeta = Path(carpeta.name)

    def escriure(self, contingut, codificacio="utf-8"):
        ruta = self.carpeta / "mesures.csv"
        ruta.write_text(contingut, encoding=codificacio)
        return str(ruta)

    def llegir(self, contingut, **opcions):
        lector = LectorCSV(self.escriure(contingut, **opcions))
        return lector.obtenir_mesures(), lector.errors

    def test_fitxer_correcte(self):
        mesures, errors = self.llegir(
            CAPCALERA
            + "2026-12-01T18:00:00,8.8.8.8,23.9\n"
            + "2026-12-01T18:00:01,8.8.8.8,21.7\n"
        )
        self.assertEqual(errors, [])
        self.assertEqual(len(mesures), 2)
        self.assertEqual(mesures[0], Mesura(datetime(2026, 12, 1, 18, 0, 0), "8.8.8.8", 23.9))

    def test_timeout_i_buit_son_paquets_perduts(self):
        mesures, errors = self.llegir(
            CAPCALERA
            + "2026-12-01T18:00:00,8.8.8.8,timeout\n"
            + "2026-12-01T18:00:01,8.8.8.8,\n"
            + "2026-12-01T18:00:02,8.8.8.8,TIMEOUT\n"
        )
        self.assertEqual(errors, [])
        self.assertTrue(all(mesura.perdut for mesura in mesures))

    def test_files_erronies_es_descarten_i_es_registren(self):
        mesures, errors = self.llegir(
            CAPCALERA
            + "2026-12-01T18:00:00,8.8.8.8,23.9\n"        # línia 2: correcta
            + "2026-12-01T18:00:01,8.8.8.8,23.1,extra\n"  # línia 3: camp de més
            + "2026-12-01T18:00:02,8.8.8.8,abc\n"         # línia 4: no numèrica
            + "2026-12-01T18:00:03,8.8.8.8,-4\n"          # línia 5: negativa
            + "01/12/2026 18h,8.8.8.8,22.0\n"             # línia 6: instant incorrecte
            + "2026-12-01T18:00:05,,22.0\n"               # línia 7: destí buit
            + "2026-12-01T18:00:06,8.8.8.8,nan\n"         # línia 8: no vàlida
        )
        self.assertEqual(len(mesures), 1)
        self.assertEqual(len(errors), 6)
        for error, linia in zip(errors, range(3, 9)):
            self.assertTrue(error.startswith(f"línia {linia}:"), error)
        self.assertIn("no numèrica", errors[1])
        self.assertIn("negativa", errors[2])

    def test_ordena_les_mesures_per_temps(self):
        mesures, _ = self.llegir(
            CAPCALERA
            + "2026-12-01T18:00:02,8.8.8.8,30\n"
            + "2026-12-01T18:00:00,8.8.8.8,10\n"
            + "2026-12-01T18:00:01,8.8.8.8,20\n"
        )
        self.assertEqual([m.latencia_ms for m in mesures], [10, 20, 30])

    def test_columnes_en_un_altre_ordre(self):
        mesures, errors = self.llegir("Desti,LATENCIA_MS,timestamp\n8.8.8.8,23.9,2026-12-01T18:00:00\n")
        self.assertEqual(errors, [])
        self.assertEqual(mesures[0].latencia_ms, 23.9)

    def test_fitxer_desat_amb_excel_amb_bom(self):
        mesures, errors = self.llegir(CAPCALERA + "2026-12-01T18:00:00,8.8.8.8,23.9\n", codificacio="utf-8-sig")
        self.assertEqual((len(mesures), errors), (1, []))

    def test_les_linies_en_blanc_s_ignoren(self):
        mesures, errors = self.llegir(CAPCALERA + "\n2026-12-01T18:00:00,8.8.8.8,23.9\n\n")
        self.assertEqual((len(mesures), errors), (1, []))

    def test_falta_una_columna(self):
        with self.assertRaises(ErrorLectura) as context:
            self.llegir("timestamp,desti\n2026-12-01T18:00:00,8.8.8.8\n")
        self.assertIn("latencia_ms", str(context.exception))

    def test_fitxer_inexistent(self):
        with self.assertRaises(ErrorLectura):
            LectorCSV(str(self.carpeta / "no_existeix.csv")).obtenir_mesures()

    def test_una_carpeta_no_es_un_fitxer(self):
        with self.assertRaises(ErrorLectura):
            LectorCSV(str(self.carpeta)).obtenir_mesures()

    def test_fitxer_buit(self):
        self.assertEqual(self.llegir(""), ([], []))

    def test_els_errors_es_reinicien_a_cada_lectura(self):
        lector = LectorCSV(self.escriure(CAPCALERA + "x,8.8.8.8,1\n"))
        lector.obtenir_mesures()
        lector.obtenir_mesures()
        self.assertEqual(len(lector.errors), 1)


class ProvesFontMesures(unittest.TestCase):
    def test_lector_csv_es_una_font_de_mesures(self):
        self.assertIsInstance(LectorCSV("mesures.csv"), FontMesures)

    def test_la_font_abstracta_no_es_pot_crear(self):
        with self.assertRaises(TypeError):
            FontMesures()


class ProvesAgrupar(unittest.TestCase):
    def test_agrupa_per_desti_mantenint_l_ordre(self):
        inici = datetime(2026, 12, 1, 18, 0, 0)
        mesures = [
            Mesura(inici, "8.8.8.8", 20.0),
            Mesura(inici, "1.1.1.1", 90.0),
            Mesura(inici.replace(second=1), "8.8.8.8", 21.0),
        ]
        grups = agrupar_per_desti(mesures)
        self.assertEqual(list(grups), ["8.8.8.8", "1.1.1.1"])
        self.assertEqual([m.latencia_ms for m in grups["8.8.8.8"]], [20.0, 21.0])

    def test_llista_buida(self):
        self.assertEqual(agrupar_per_desti([]), {})


if __name__ == "__main__":
    unittest.main()

"""Proves d'integració del flux principal: CSV -> mètriques -> classificació -> resum."""

import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

import main

DADES = Path(__file__).resolve().parent.parent / "dades"


def executar(*arguments):
    sortida, errors = io.StringIO(), io.StringIO()
    with redirect_stdout(sortida), redirect_stderr(errors):
        codi = main.main([str(a) for a in arguments])
    return codi, sortida.getvalue(), errors.getvalue()


class ProvesFluxPrincipal(unittest.TestCase):
    def test_connexio_bona_es_excel_lent(self):
        codi, sortida, _ = executar("fitxer", DADES / "connexio_bona.csv")
        self.assertEqual(codi, 0)
        self.assertIn("120 enviats · 120 rebuts · pèrdua 0.0 %", sortida)
        self.assertIn("Qualitat global: EXCEL·LENT", sortida)

    def test_amb_pics_queda_limitada_per_la_perdua(self):
        codi, sortida, _ = executar("fitxer", DADES / "amb_pics.csv")
        self.assertEqual(codi, 0)
        self.assertIn("pèrdua 2.0 %", sortida)
        self.assertIn("màx 187.3", sortida)
        self.assertIn("Qualitat global: ACCEPTABLE (limitada per: pèrdua)", sortida)

    def test_amb_errors_descarta_files_i_analitza_cada_desti(self):
        codi, sortida, _ = executar("fitxer", DADES / "amb_errors.csv")
        self.assertEqual(codi, 0)
        self.assertIn("Files descartades (6)", sortida)
        self.assertEqual(sortida.count("=== Informe"), 2)
        self.assertIn("· 8.8.8.8 ===", sortida)
        self.assertIn("· 1.1.1.1 ===", sortida)

    def test_opcio_desti(self):
        codi, sortida, _ = executar("fitxer", DADES / "amb_errors.csv", "--desti", "1.1.1.1")
        self.assertEqual(codi, 0)
        self.assertEqual(sortida.count("=== Informe"), 1)
        self.assertIn("· 1.1.1.1 ===", sortida)


class ProvesErrors(unittest.TestCase):
    def test_fitxer_inexistent_dona_un_missatge_clar(self):
        codi, sortida, errors = executar("fitxer", DADES / "no_existeix.csv")
        self.assertEqual(codi, 1)
        self.assertIn("Error: no s'ha trobat el fitxer", errors)
        self.assertNotIn("Traceback", errors)
        self.assertEqual(sortida, "")

    def test_desti_que_no_existeix(self):
        codi, _, errors = executar("fitxer", DADES / "connexio_bona.csv", "--desti", "9.9.9.9")
        self.assertEqual(codi, 1)
        self.assertIn("9.9.9.9", errors)

    def test_fitxer_de_llindars_inexistent(self):
        codi, _, errors = executar("fitxer", DADES / "connexio_bona.csv", "--llindars", DADES / "no.json")
        self.assertEqual(codi, 1)
        self.assertIn("llindars", errors)

    def test_arguments_incorrectes(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as context:
            main.main(["fitxer"])
        self.assertEqual(context.exception.code, 2)


if __name__ == "__main__":
    unittest.main()

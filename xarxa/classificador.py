"""Classificació de la qualitat global (apartat 3.4 del L2).

La valoració per usos (3.5) i DetectorAnomalies (3.6) es faran per a
l'entrega final.
"""

from __future__ import annotations

import json
from numbers import Real

from xarxa.model import Metriques

NIVELLS = ("EXCEL·LENT", "BO", "ACCEPTABLE", "DOLENT")
METRIQUES = ("latencia", "jitter", "perdua")


class ErrorConfiguracio(Exception):
    """El fitxer de llindars no existeix o no té el format esperat."""


class Classificador:
    """Assigna un nivell de qualitat a cada mètrica i el nivell global.

    Els llindars arriben en un diccionari amb el format de config/llindars.json:
    per a cada mètrica, 3 valors que separen els 4 nivells (valor <= llindar).
    """

    def __init__(self, llindars: dict):
        self._validar(llindars)
        self.llindars = llindars

    @classmethod
    def des_de_fitxer(cls, ruta: str) -> "Classificador":
        """Crea un classificador amb els llindars d'un fitxer JSON."""
        try:
            with open(ruta, encoding="utf-8") as fitxer:
                llindars = json.load(fitxer)
        except OSError:
            raise ErrorConfiguracio(f"no s'ha pogut obrir el fitxer de llindars '{ruta}'") from None
        except json.JSONDecodeError as error:
            raise ErrorConfiguracio(
                f"el fitxer de llindars '{ruta}' no és un JSON vàlid (línia {error.lineno}: {error.msg})"
            ) from None
        return cls(llindars)

    @staticmethod
    def _validar(llindars: dict) -> None:
        globals_ = llindars.get("global") if isinstance(llindars, dict) else None
        if not isinstance(globals_, dict):
            raise ErrorConfiguracio("als llindars hi falta la secció 'global'")
        for metrica in METRIQUES:
            valors = globals_.get(metrica)
            correcte = (
                isinstance(valors, list)
                and len(valors) == len(NIVELLS) - 1
                and all(isinstance(v, Real) and not isinstance(v, bool) for v in valors)
                and all(a <= b for a, b in zip(valors, valors[1:]))
            )
            if not correcte:
                raise ErrorConfiguracio(
                    f"'global.{metrica}' ha de ser una llista de {len(NIVELLS) - 1} nombres en ordre creixent"
                )

    def nivell_metrica(self, metrica: str, valor: float) -> int:
        """Índex del nivell (0 = excel·lent ... 3 = dolent): el primer llindar que no se supera."""
        for index, llindar in enumerate(self.llindars["global"][metrica]):
            if valor <= llindar:
                return index
        return len(NIVELLS) - 1

    def nivell_global(self, metriques: Metriques) -> tuple[str, list[str]]:
        """Retorna el nivell global i les mètriques que el limiten.

        El nivell global és el de la pitjor mètrica. Les mètriques que no es
        poden calcular (None) no es tenen en compte. Si el nivell és excel·lent,
        no hi ha cap mètrica que el limiti i la llista és buida.
        """
        valors = {
            "latencia": metriques.mitjana,
            "jitter": metriques.jitter,
            "perdua": metriques.perdua_pct,
        }
        nivells = {
            metrica: self.nivell_metrica(metrica, valor)
            for metrica, valor in valors.items()
            if valor is not None
        }
        pitjor = max(nivells.values())  # la pèrdua sempre es pot calcular
        if pitjor == 0:
            return NIVELLS[0], []
        limitada_per = [metrica for metrica, nivell in nivells.items() if nivell == pitjor]
        return NIVELLS[pitjor], limitada_per

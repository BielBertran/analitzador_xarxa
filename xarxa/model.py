"""Classes de dades compartides: Mesura, Metriques i Anomalia.

Aquestes classes només guarden informació: no llegeixen fitxers ni escriuen a
la pantalla. Les fan servir tots els altres mòduls, de manera que cap mòdul de
processament depèn d'un altre i s'eviten les importacions circulars.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Mesura:
    """Una mesura individual: instant, destí i latència d'anada i tornada (RTT).

    Si latencia_ms és None, el paquet s'ha perdut.
    """

    timestamp: datetime
    desti: str
    latencia_ms: float | None

    @property
    def perdut(self) -> bool:
        """True si el paquet no ha arribat (no té latència)."""
        return self.latencia_ms is None


@dataclass
class Metriques:
    """Indicadors calculats per a un destí.

    Els valors en ms són None quan no es poden calcular: la mitjana, el mínim
    i el màxim necessiten almenys 1 paquet rebut, i la desviació i el jitter,
    almenys 2.
    """

    enviats: int
    rebuts: int
    mitjana: float | None
    minim: float | None
    maxim: float | None
    desviacio: float | None
    jitter: float | None
    perdua_pct: float

    def a_dict(self) -> dict:
        """Retorna les mètriques amb els noms de l'informe JSON (apartat 2.5 del L2)."""
        return {
            "enviats": self.enviats,
            "rebuts": self.rebuts,
            "latencia_mitjana_ms": _arrodonir(self.mitjana),
            "latencia_min_ms": _arrodonir(self.minim),
            "latencia_max_ms": _arrodonir(self.maxim),
            "desviacio_ms": _arrodonir(self.desviacio),
            "jitter_ms": _arrodonir(self.jitter),
            "perdua_pct": _arrodonir(self.perdua_pct),
        }


@dataclass(frozen=True)
class Anomalia:
    """Una anomalia detectada (pic de latència o ràfega de pèrdua).

    La fa servir DetectorAnomalies, previst per a l'entrega final.
    """

    tipus: str
    inici: datetime
    valor: float
    descripcio: str = ""


def _arrodonir(valor: float | None) -> float | None:
    return None if valor is None else round(valor, 2)

"""Fonts de mesures.

- FontMesures: interfície comuna per a qualsevol origen de mesures (abstracta).
- LectorCSV: llegeix i valida un fitxer CSV.
- GeneradorPing: previst per a l'entrega final (RF2).
"""

from __future__ import annotations

import csv
import math
import os
from abc import ABC, abstractmethod
from datetime import datetime

from xarxa.model import Mesura

COLUMNES = ("timestamp", "desti", "latencia_ms")
FORMAT_INSTANT = "%Y-%m-%dT%H:%M:%S"
VALORS_PERDUT = ("", "timeout")


class ErrorLectura(Exception):
    """Error que impedeix llegir el fitxer: no existeix, no es pot obrir o la capçalera no és correcta."""


class FontMesures(ABC):
    """Interfície comuna per a qualsevol origen de mesures.

    La resta del programa només fa servir obtenir_mesures(), de manera que
    pot tractar igual un fitxer CSV que (més endavant) les mesures de ping.
    """

    @abstractmethod
    def obtenir_mesures(self) -> list[Mesura]:
        """Retorna les mesures vàlides, ordenades per temps."""


class LectorCSV(FontMesures):
    """Llegeix mesures d'un fitxer CSV amb les columnes timestamp, desti i latencia_ms.

    Les files incorrectes es descarten i es registren a self.errors amb el
    número de línia i el motiu. Una latència buida o 'timeout' és un paquet perdut.
    """

    def __init__(self, ruta: str):
        self.ruta = ruta
        self.errors: list[str] = []
        self._index: dict[str, int] = {}
        self._num_columnes = 0

    def obtenir_mesures(self) -> list[Mesura]:
        self.errors = []
        if os.path.isdir(self.ruta):
            raise ErrorLectura(f"'{self.ruta}' és una carpeta, no un fitxer")
        try:
            # utf-8-sig: accepta també els CSV desats amb Excel, que comencen amb un BOM.
            with open(self.ruta, newline="", encoding="utf-8-sig") as fitxer:
                return self._llegir(csv.reader(fitxer))
        except FileNotFoundError:
            raise ErrorLectura(f"no s'ha trobat el fitxer '{self.ruta}'") from None
        except PermissionError:
            raise ErrorLectura(f"no hi ha permís per llegir '{self.ruta}'") from None
        except UnicodeDecodeError:
            raise ErrorLectura(f"'{self.ruta}' no és un fitxer de text en UTF-8") from None
        except csv.Error as error:
            raise ErrorLectura(f"'{self.ruta}' no té un format CSV vàlid ({error})") from None
        except OSError as error:
            raise ErrorLectura(f"no s'ha pogut llegir '{self.ruta}' ({error.strerror})") from None

    def _llegir(self, lector) -> list[Mesura]:
        capcalera = next(lector, None)
        if capcalera is None:
            return []  # fitxer buit: el main ho avisa
        self._preparar_columnes(capcalera)

        mesures = []
        for fila in lector:
            if not fila:
                continue  # línia en blanc
            try:
                mesures.append(self._parsejar_fila(fila))
            except ValueError as error:
                self.errors.append(f"línia {lector.line_num}: {error}")

        # El jitter i les ràfegues depenen de l'ordre: si el fitxer no està ordenat, l'ordenem.
        mesures.sort(key=lambda mesura: mesura.timestamp)
        return mesures

    def _preparar_columnes(self, capcalera: list[str]) -> None:
        noms = [nom.strip().lower() for nom in capcalera]
        falten = [columna for columna in COLUMNES if columna not in noms]
        if falten:
            raise ErrorLectura(
                f"a la capçalera de '{self.ruta}' hi falta: {', '.join(falten)}. "
                f"Columnes esperades: {', '.join(COLUMNES)}"
            )
        self._index = {columna: noms.index(columna) for columna in COLUMNES}
        self._num_columnes = len(noms)

    def _parsejar_fila(self, fila: list[str]) -> Mesura:
        """Converteix una fila en una Mesura. Llança ValueError amb el motiu si no és vàlida."""
        if len(fila) != self._num_columnes:
            raise ValueError(f"s'esperaven {self._num_columnes} camps i n'hi ha {len(fila)}")
        instant = _llegir_instant(fila[self._index["timestamp"]])
        desti = fila[self._index["desti"]].strip()
        if not desti:
            raise ValueError("el destí és buit")
        latencia = _llegir_latencia(fila[self._index["latencia_ms"]])
        return Mesura(instant, desti, latencia)


def _llegir_instant(text: str) -> datetime:
    text = text.strip()
    try:
        return datetime.strptime(text, FORMAT_INSTANT)
    except ValueError:
        raise ValueError(
            f"instant amb format incorrecte ('{text}'); s'esperava AAAA-MM-DDTHH:MM:SS"
        ) from None


def _llegir_latencia(text: str) -> float | None:
    text = text.strip()
    if text.lower() in VALORS_PERDUT:
        return None  # paquet perdut
    try:
        valor = float(text)
    except ValueError:
        raise ValueError(f"latència no numèrica ('{text}')") from None
    if not math.isfinite(valor):
        raise ValueError(f"latència no vàlida ('{text}')")
    if valor < 0:
        raise ValueError(f"latència negativa ({text})")
    return valor


def agrupar_per_desti(mesures: list[Mesura]) -> dict[str, list[Mesura]]:
    """Agrupa les mesures en un diccionari destí -> llista de mesures.

    Es manté l'ordre de les mesures dins de cada grup (per temps, si l'entrada ho està).
    """
    grups: dict[str, list[Mesura]] = {}
    for mesura in mesures:
        grups.setdefault(mesura.desti, []).append(mesura)
    return grups

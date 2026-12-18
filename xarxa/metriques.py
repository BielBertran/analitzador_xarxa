"""Càlcul dels indicadors de qualitat (apartats 3.1 a 3.3 del L2).

Aquest mòdul no llegeix fitxers ni escriu a la pantalla: rep una llista de
mesures i retorna un objecte Metriques, de manera que es pot provar amb
dades creades dins dels tests.
"""

from __future__ import annotations

import statistics

from xarxa.model import Mesura, Metriques

MIN_MESURES_FIABLES = 50


class CalculadorMetriques:
    """Calcula les mètriques de les mesures d'un sol destí, ordenades per temps."""

    def calcular(self, mesures: list[Mesura]) -> Metriques:
        if not mesures:
            raise ValueError("no hi ha cap mesura per calcular les mètriques")

        latencies = [mesura.latencia_ms for mesura in mesures if not mesura.perdut]
        enviats = len(mesures)
        rebuts = len(latencies)
        perdua_pct = (enviats - rebuts) / enviats * 100

        if rebuts > 0:
            mitjana = statistics.fmean(latencies)
            minim = min(latencies)
            maxim = max(latencies)
        else:
            mitjana = minim = maxim = None

        # Desviació estàndard mostral (divideix per m - 1): necessita 2 valors.
        desviacio = statistics.stdev(latencies) if rebuts >= 2 else None

        return Metriques(
            enviats=enviats,
            rebuts=rebuts,
            mitjana=mitjana,
            minim=minim,
            maxim=maxim,
            desviacio=desviacio,
            jitter=self.jitter(latencies),
            perdua_pct=perdua_pct,
        )

    @staticmethod
    def jitter(latencies: list[float]) -> float | None:
        """Mitjana de |L(i) - L(i-1)| entre paquets rebuts consecutius.

        La llista només conté els paquets rebuts: si se n'ha perdut un, es
        compara l'anterior amb el següent que arriba. Amb menys de 2 valors
        no es pot calcular i retorna None.
        """
        if len(latencies) < 2:
            return None
        diferencies = [abs(actual - anterior) for anterior, actual in zip(latencies, latencies[1:])]
        return sum(diferencies) / len(diferencies)

    @staticmethod
    def avisos(metriques: Metriques) -> list[str]:
        """Avisos sobre la fiabilitat de les mètriques (apartat 2.6 del L2)."""
        avisos = []
        if metriques.rebuts == 0:
            avisos.append("no s'ha rebut cap paquet: comprova el destí o el tallafoc.")
        elif metriques.rebuts < 2:
            avisos.append("menys de 2 paquets rebuts: la desviació i el jitter no es poden calcular (n/d).")
        if metriques.enviats < MIN_MESURES_FIABLES:
            nom = "mesura" if metriques.enviats == 1 else "mesures"
            avisos.append(
                f"només hi ha {metriques.enviats} {nom} (menys de {MIN_MESURES_FIABLES}): "
                "el percentatge de pèrdua és poc fiable."
            )
        return avisos

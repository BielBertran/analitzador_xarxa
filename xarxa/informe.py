"""Presentació dels resultats d'un destí.

A la beta, l'informe es mostra a la terminal. Desar-lo en JSON o CSV (RF9)
és per a l'entrega final.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from xarxa.model import Metriques

NOMS_METRIQUES = {"latencia": "latència", "jitter": "jitter", "perdua": "pèrdua"}


@dataclass
class Informe:
    """Agrupa els resultats de l'anàlisi d'un destí i els presenta."""

    desti: str
    origen: str
    metriques: Metriques
    nivell: str
    limitada_per: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    files_descartades: int = 0

    def text(self) -> str:
        """Retorna el resum en text. Es separa de mostrar() per poder-lo provar."""
        m = self.metriques
        linies = [f"=== Informe de qualitat de xarxa · {self.desti} ==="]

        origen = f"Origen: {self.origen}"
        if self.files_descartades == 1:
            origen += " (1 fila descartada)"
        elif self.files_descartades > 1:
            origen += f" ({self.files_descartades} files descartades)"
        linies.append(origen)

        linies.append(f"Paquets: {m.enviats} enviats · {m.rebuts} rebuts · pèrdua {m.perdua_pct:.1f} %")
        linies.append(
            f"Latència (ms): mitjana {_format(m.mitjana)} · mín {_format(m.minim)} · "
            f"màx {_format(m.maxim)} · σ {_format(m.desviacio)}"
        )
        linies.append(f"Jitter: {_format(m.jitter, ' ms')}")

        qualitat = f"Qualitat global: {self.nivell}"
        if self.limitada_per:
            noms = ", ".join(NOMS_METRIQUES.get(nom, nom) for nom in self.limitada_per)
            qualitat += f" (limitada per: {noms})"
        linies.append(qualitat)

        for avis in self.avisos:
            linies.append(f"Avís: {avis}")
        return "\n".join(linies)

    def mostrar(self) -> None:
        print(self.text())


def _format(valor: float | None, unitat: str = "") -> str:
    return "n/d" if valor is None else f"{valor:.1f}{unitat}"

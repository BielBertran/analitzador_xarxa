"""Interfície de terminal de l'analitzador de qualitat de xarxa (versió beta, L3).

Ús:
    python main.py fitxer dades/connexio_bona.csv
    python main.py fitxer dades/amb_errors.csv --desti 1.1.1.1
    python main.py fitxer dades/amb_pics.csv --llindars config/llindars.json

L'ordre ping i l'opció --desar s'afegiran a l'entrega final.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from xarxa.classificador import Classificador, ErrorConfiguracio
from xarxa.informe import Informe
from xarxa.lectura import ErrorLectura, LectorCSV, agrupar_per_desti
from xarxa.metriques import CalculadorMetriques
from xarxa.model import Mesura

LLINDARS_PER_DEFECTE = Path(__file__).resolve().parent / "config" / "llindars.json"
MAX_ERRORS_MOSTRATS = 10


def crear_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="Analitzador de qualitat de xarxa: latència, jitter i pèrdua de paquets (versió beta).",
    )
    ordres = parser.add_subparsers(dest="ordre", required=True, metavar="ordre")

    fitxer = ordres.add_parser("fitxer", help="analitza les mesures d'un fitxer CSV")
    fitxer.add_argument("ruta", help="fitxer CSV amb les columnes timestamp, desti i latencia_ms")
    fitxer.add_argument("--desti", help="analitza només aquest destí")
    fitxer.add_argument(
        "--llindars",
        default=str(LLINDARS_PER_DEFECTE),
        help="fitxer JSON amb els llindars de classificació (per defecte, config/llindars.json)",
    )
    return parser


def analitzar(
    mesures: list[Mesura],
    origen: str,
    classificador: Classificador,
    files_descartades: int = 0,
) -> Informe:
    """Flux principal per a un destí: mesures -> mètriques -> classificació -> informe."""
    calculador = CalculadorMetriques()
    metriques = calculador.calcular(mesures)
    nivell, limitada_per = classificador.nivell_global(metriques)
    return Informe(
        desti=mesures[0].desti,
        origen=origen,
        metriques=metriques,
        nivell=nivell,
        limitada_per=limitada_per,
        avisos=calculador.avisos(metriques),
        files_descartades=files_descartades,
    )


def mostrar_errors(errors: list[str]) -> None:
    if not errors:
        return
    print(f"Files descartades ({len(errors)}):")
    for error in errors[:MAX_ERRORS_MOSTRATS]:
        print(f"  - {error}")
    if len(errors) > MAX_ERRORS_MOSTRATS:
        print(f"  ... i {len(errors) - MAX_ERRORS_MOSTRATS} més")
    print()


def ordre_fitxer(args: argparse.Namespace) -> int:
    try:
        classificador = Classificador.des_de_fitxer(args.llindars)
        lector = LectorCSV(args.ruta)
        mesures = lector.obtenir_mesures()
    except (ErrorConfiguracio, ErrorLectura) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    mostrar_errors(lector.errors)

    grups = agrupar_per_desti(mesures)
    if args.desti is not None:
        if args.desti not in grups:
            disponibles = ", ".join(grups) or "cap"
            print(
                f"Error: no hi ha mesures vàlides del destí '{args.desti}'. Destins del fitxer: {disponibles}",
                file=sys.stderr,
            )
            return 1
        grups = {args.desti: grups[args.desti]}

    if not grups:
        print("Avís: el fitxer no conté cap mesura vàlida. No es genera cap informe.")
        return 1

    for numero, mesures_desti in enumerate(grups.values()):
        if numero > 0:
            print()
        informe = analitzar(mesures_desti, args.ruta, classificador, len(lector.errors))
        informe.mostrar()
    return 0


def main(argv: list[str] | None = None) -> int:
    # La consola de Windows pot no tenir alguns caràcters (σ, ·): els substituïm en lloc de fallar.
    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(errors="replace")

    args = crear_parser().parse_args(argv)
    if args.ordre == "fitxer":
        return ordre_fitxer(args)
    return 1


if __name__ == "__main__":
    sys.exit(main())

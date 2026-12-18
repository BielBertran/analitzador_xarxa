# analitzador_xarxa

Analitzador de qualitat de xarxa (latència, jitter i pèrdua) · Projecte Final de Fonaments d'Enginyeria de Software (UAB, 2026-27).

| Membre | NIU |
|---|---|
| Marouane Boukabous Bekkaoui | 1792259 |
| Biel Bertran Sanchez | 1796607 |

L'aplicació llegeix mesures de latència (RTT, com les de `ping`), calcula els indicadors de qualitat, classifica la connexió en quatre nivells (excel·lent, bo, acceptable, dolent) i indica quina mètrica la limita.

## Estat: versió beta (L3)

**Funciona ara (flux principal):** fitxer CSV → validació → mètriques → classificació → resum a la terminal.

- Lectura i validació del CSV: les files incorrectes es descarten i es mostra el número de línia i el motiu (RF1, RF3).
- Latència mitjana, mínima, màxima i desviació estàndard; jitter i percentatge de pèrdua (RF4).
- Nivell de qualitat global i mètrica que el limita (RF5), amb els llindars llegits de `config/llindars.json` (RF10).
- Si el fitxer té diversos destins, cada destí s'analitza per separat.

**Pendent per a l'entrega final (07/01/2027):** mesures pròpies amb `ping` (RF2), valoració per a navegació, videotrucada i jocs (RF6), detecció d'anomalies (RF7) i desar l'informe en JSON o CSV (RF9).

## Requisits

Python 3.8 o superior (provat amb 3.8, 3.10, 3.11 i 3.13). Només es fa servir la biblioteca estàndard: no cal instal·lar res.

## Com s'executa

Des de la carpeta del projecte:

```
python main.py fitxer dades/connexio_bona.csv
python main.py fitxer dades/amb_pics.csv
python main.py fitxer dades/amb_errors.csv
python main.py fitxer dades/amb_errors.csv --desti 1.1.1.1
```

Opcions de l'ordre `fitxer`:

| Opció | Què fa |
|---|---|
| `ruta` | Fitxer CSV amb les mesures (obligatori). |
| `--desti IP` | Analitza només aquest destí. |
| `--llindars FITXER` | Fitxer JSON amb els llindars (per defecte, `config/llindars.json`). |

`python main.py -h` i `python main.py fitxer -h` mostren l'ajuda.

Exemple de sortida (`python main.py fitxer dades/amb_pics.csv`):

```
=== Informe de qualitat de xarxa · 8.8.8.8 ===
Origen: dades/amb_pics.csv
Paquets: 150 enviats · 147 rebuts · pèrdua 2.0 %
Latència (ms): mitjana 24.8 · mín 14.0 · màx 187.3 · σ 13.8
Jitter: 5.6 ms
Qualitat global: ACCEPTABLE (limitada per: pèrdua)
```

## Format del fitxer CSV

```
timestamp,desti,latencia_ms
2026-12-01T18:00:00,8.8.8.8,23.9
2026-12-01T18:00:01,8.8.8.8,timeout
2026-12-01T18:00:02,8.8.8.8,
```

| Columna | Format |
|---|---|
| `timestamp` | `AAAA-MM-DDTHH:MM:SS`. Si les files no estan ordenades, el programa les ordena. |
| `desti` | IP o nom de host. No pot ser buit. |
| `latencia_ms` | RTT en mil·lisegons (nombre ≥ 0, amb punt decimal). Buit o `timeout` = paquet perdut. |

Les columnes poden estar en qualsevol ordre. També s'accepten els CSV desats amb Excel (UTF-8 amb BOM).

## Fitxers d'exemple

| Fitxer | Contingut | Resultat |
|---|---|---|
| `dades/connexio_bona.csv` | 120 mesures estables, sense pèrdua | EXCEL·LENT |
| `dades/amb_pics.csv` | 150 mesures amb un pic de 187,3 ms i 3 paquets perduts seguits | ACCEPTABLE (limitada per la pèrdua) |
| `dades/amb_errors.csv` | Dos destins, files desordenades i 6 files incorrectes de tipus diferents | 6 files descartades; DOLENT per a tots dos destins |

## Proves

```
python -m unittest discover -s tests -v
```

| Fitxer | Què comprova |
|---|---|
| `tests/test_metriques.py` | Mitjana, mínim, màxim, desviació, pèrdua, jitter (`[10, 20, 10]` → 10 ms, els perduts se salten) i avisos. |
| `tests/test_classificador.py` | Valors al límit (50 → excel·lent, 50,1 → bo), nivell global = pitjor mètrica, lectura i validació de `llindars.json`. |
| `tests/test_lectura.py` | Files errònies descartades amb el número de línia, `timeout` i buit = perdut, ordenació, BOM, capçalera incorrecta, fitxer inexistent o buit. |
| `tests/test_main.py` | Flux complet amb els fitxers d'exemple i errors de la línia d'ordres (codi de sortida i missatge clar). |

## Estructura

```
analitzador_xarxa/
├── main.py                 # interfície de terminal (argparse)
├── xarxa/
│   ├── model.py            # Mesura, Metriques, Anomalia (dataclasses)
│   ├── lectura.py          # FontMesures (abstracta), LectorCSV
│   ├── metriques.py        # CalculadorMetriques
│   ├── classificador.py    # Classificador
│   └── informe.py          # Informe
├── config/llindars.json    # llindars de classificació
├── dades/                  # fitxers CSV d'exemple
└── tests/                  # proves unitàries (unittest)
```

Les classes de càlcul (`CalculadorMetriques`, `Classificador`) no llegeixen fitxers ni escriuen a la pantalla, de manera que es poden provar amb dades creades dins dels tests.

## Llindars de classificació

Cada mètrica rep un nivell (valor ≤ llindar) i el nivell global és el de la pitjor mètrica:

| Mètrica | Excel·lent | Bo | Acceptable | Dolent |
|---|---|---|---|---|
| Latència mitjana (RTT) | ≤ 50 ms | ≤ 100 ms | ≤ 200 ms | > 200 ms |
| Jitter | ≤ 10 ms | ≤ 20 ms | ≤ 40 ms | > 40 ms |
| Pèrdua | ≤ 0,5 % | ≤ 1 % | ≤ 3 % | > 3 % |

Es poden canviar a `config/llindars.json` sense tocar el codi.

## Dificultats i feina pendent

**Dificultats fins ara**

- Configurar Git a Windows (identitat de l'autor, avisos de salts de línia LF/CRLF).
- La consola de Windows pot no mostrar alguns caràcters (σ, ·): el programa els substitueix en lloc de fallar.
- Decidir què fer quan una mètrica no es pot calcular (per exemple, el jitter amb un sol paquet rebut): es mostra "n/d" i no es té en compte per classificar.
- Retard respecte de la planificació del L2: la beta s'ha fet en menys dies dels previstos.
- Instal·lació de Git i primers commits en grup: en un dels ordinadors no hi havia Git instal·lat i el CMD no reconeixia l'ordre, així que primer l'hem hagut d'instal·lar i aprendre a fer servir el flux de treball bàsic (configurar la identitat, fer commits..,)
- Preparació de dades de prova sintètiques: crear a mà fitxers CSV amb casos concrets per poder provar pics de latència, ràfegues de pèrdua i tots els tipus d'error possibles.
- Control d'errors sense traces de Python: assegurar que cap entrada incorrecta (fitxer inexistent, carpeta, columnes que falten, fitxer de llindars invàlid o arguments erronis) provoqui una excepció sinó un missatge clar a la terminal amb codi de sortida 1.

**Feina pendent per a l'entrega final**

| Tasca | Requisit |
|---|---|
| `GeneradorPing` (Windows, Linux i macOS) i ordre `ping` | RF2 |
| Valoració per a navegació, videotrucada i jocs en línia | RF6 |
| `DetectorAnomalies`: pics (mediana + 3·MAD) i ràfegues de pèrdua | RF7 |
| Desar l'informe en JSON o CSV (opció `--desar`) | RF9 |
| Proves del parser de ping, del detector i de l'informe desat | RNF5 |
| Memòria en PDF, vídeo de demostració i versió final etiquetada (v1.0) | — |

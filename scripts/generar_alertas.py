"""Genera las alertas de inventario para uno o varios meses.

Ejemplos, desde la raíz del proyecto:
    python scripts/generar_alertas.py --todos
    python scripts/generar_alertas.py --periodo 202603 202604
    python scripts/generar_alertas.py --balanza ruta/202603_Balanza.xlsx --kardex ruta/INV_Kardex_202603.xlsx
    python scripts/generar_alertas.py --todos --formato csv

Salida por mes en data/processed/alertas: alertas_AAAAMM.xlsx con las hojas alertas,
verificacion, calidad y resumen; con --formato csv, alertas_AAAAMM.csv y verificacion_AAAAMM.csv.
Si se procesa más de un mes, también alertas_todos con todos los meses juntos.
"""

import argparse
import re
from pathlib import Path

import pandas as pd

from alertas_inventario import buscar_archivos, calidad, procesar_mes, resumen


def main() -> None:
    raiz = Path.cwd()
    if not (raiz / "pyproject.toml").exists():
        raiz = raiz.parent

    parser = argparse.ArgumentParser(
        description="Genera las alertas de inventario a partir de la balanza y el kardex."
    )
    parser.add_argument("--balanza", type=Path, help="Excel de la balanza de un mes")
    parser.add_argument("--kardex", type=Path, help="Excel del kardex del mismo mes")
    parser.add_argument(
        "--periodo",
        nargs="+",
        help="Periodos AAAAMM a buscar en --dataset. Con --balanza y --kardex es el periodo de "
        "esos archivos; si no se da, se toma del nombre del kardex.",
    )
    parser.add_argument("--todos", action="store_true", help="Procesa todos los meses que haya en --dataset")
    parser.add_argument("--dataset", type=Path, default=raiz / "data" / "raw" / "Inventarios" / "Dataset")
    parser.add_argument("--salida", type=Path, default=raiz / "data" / "processed" / "alertas")
    parser.add_argument("--formato", choices=["xlsx", "csv"], default="xlsx")
    args = parser.parse_args()

    if args.balanza or args.kardex:
        if not (args.balanza and args.kardex):
            parser.error("--balanza y --kardex van juntos")
        encontrado = re.search(r"\d{6}", args.kardex.name)
        if args.periodo:
            periodos = args.periodo[:1]
        elif encontrado:
            periodos = [encontrado.group()]
        else:
            parser.error("el nombre del kardex no trae el periodo AAAAMM; pásalo con --periodo")
    elif args.todos:
        periodos = set()
        for archivo in (args.dataset / "02. Kardex").glob("*.xlsx"):
            encontrado = re.search(r"\d{6}", archivo.name)
            if encontrado and not archivo.name.startswith("~$"):
                periodos.add(encontrado.group())
        periodos = sorted(periodos)
    elif args.periodo:
        periodos = args.periodo
    else:
        parser.error("usa --todos, --periodo AAAAMM o --balanza y --kardex")

    meses = []
    for aaaamm in periodos:
        if not re.fullmatch(r"20\d{2}(0[1-9]|1[0-2])", aaaamm):
            parser.error(f"periodo inválido: {aaaamm} (formato AAAAMM)")
        periodo = pd.Timestamp(f"{aaaamm[:4]}-{aaaamm[4:]}-01")
        if args.balanza:
            meses.append((periodo, args.balanza, args.kardex))
            continue
        try:
            archivo_balanza, archivo_kardex = buscar_archivos(args.dataset, periodo)
        except StopIteration:
            parser.error(f"no encontré balanza y kardex de {aaaamm} en {args.dataset}")
        meses.append((periodo, archivo_balanza, archivo_kardex))
    if not meses:
        parser.error(f"no encontré kardex en {args.dataset / '02. Kardex'}")

    args.salida.mkdir(parents=True, exist_ok=True)
    tablas = []
    for periodo, archivo_balanza, archivo_kardex in meses:
        aaaamm = periodo.strftime("%Y%m")
        tabla, verificacion = procesar_mes(archivo_balanza, archivo_kardex, periodo)
        if args.formato == "xlsx":
            destino = args.salida / f"alertas_{aaaamm}.xlsx"
            with pd.ExcelWriter(destino) as excel:
                tabla.to_excel(excel, sheet_name="alertas", index=False)
                verificacion.to_excel(excel, sheet_name="verificacion", index=False)
                calidad(tabla).to_excel(excel, sheet_name="calidad")
                resumen(tabla).to_excel(excel, sheet_name="resumen")
        else:
            destino = args.salida / f"alertas_{aaaamm}.csv"
            tabla.to_csv(destino, index=False, encoding="utf-8-sig")
            verificacion.to_csv(
                args.salida / f"verificacion_{aaaamm}.csv", index=False, encoding="utf-8-sig"
            )
        print(f"\n{aaaamm}: {archivo_balanza.name} + {archivo_kardex.name} -> {destino} ({len(tabla)} filas)")
        print(verificacion.to_string(index=False))
        tablas.append(tabla)

    # Todos los meses en una sola tabla, para el dashboard (filtro por la columna periodo)
    if len(tablas) > 1:
        todos = pd.concat(tablas, ignore_index=True)
        destino = args.salida / f"alertas_todos.{args.formato}"
        if args.formato == "xlsx":
            todos.to_excel(destino, sheet_name="alertas", index=False)
        else:
            todos.to_csv(destino, index=False, encoding="utf-8-sig")
        print(f"\nTodos los meses: {destino} ({len(todos)} filas)")


if __name__ == "__main__":
    main()
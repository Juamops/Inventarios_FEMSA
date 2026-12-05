"""Funciones del Entregable 1 (notebook de pandas) para cualquier mes.

Cada función es una celda del notebook con el mismo código. Lo único que cambia es que
el periodo, que en el notebook estaba fijo en 2026-01-01, entra como parámetro.
"""

from pathlib import Path

import pandas as pd


def buscar_archivos(dataset: Path, periodo: pd.Timestamp) -> tuple[Path, Path]:
    """Balanza y kardex del periodo dentro de Dataset (celda 1)."""
    aaaamm = periodo.strftime("%Y%m")
    archivo_balanza = next((dataset / "01. Balanza").glob(f"*{aaaamm}*.xlsx"))
    archivo_kardex = next((dataset / "02. Kardex").glob(f"*{aaaamm}*.xlsx"))
    return archivo_balanza, archivo_kardex


def leer_balanza(archivo_balanza: Path, periodo: pd.Timestamp) -> pd.DataFrame:
    """Hoja FCV desde la fila 8; las siete primeras son título y encabezado (celda 2)."""
    excel_balanza = pd.ExcelFile(archivo_balanza, engine="openpyxl")
    hoja_fcv = next(
        nombre
        for nombre in excel_balanza.sheet_names
        if nombre.strip().upper().startswith("FCV")
    )
    columnas_balanza = [
        "cuenta",
        "descripcion",
        "altas_debito",
        "altas_credito",
        "balance_debito",
        "balance_credito",
        "inventario_debito",
        "inventario_credito",
        "perdida_ganancia_debito",
        "perdida_ganancia_credito",
        "movimiento",
    ]
    balanza = pd.read_excel(
        archivo_balanza,
        sheet_name=hoja_fcv,
        header=None,
        skiprows=7,
        usecols="A:K",
        names=columnas_balanza,
        engine="openpyxl",
    )
    balanza["periodo"] = periodo
    balanza["cuenta"] = balanza["cuenta"].astype("string").str.strip()
    balanza = balanza.loc[balanza["cuenta"].notna() & balanza["cuenta"].ne("")].copy()
    for columna in columnas_balanza[2:]:
        balanza[columna] = pd.to_numeric(balanza[columna], errors="coerce")
    return balanza


def excel_a_fecha(serie: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(serie):
        return pd.to_datetime(serie)
    numeros = pd.to_numeric(serie, errors="coerce")
    if float(numeros.notna().mean()) > 0.5:
        return pd.to_datetime(numeros, unit="D", origin="1899-12-30", errors="coerce")
    return pd.to_datetime(serie, errors="coerce")


def leer_kardex(archivo_kardex: Path, periodo: pd.Timestamp) -> pd.DataFrame:
    """Hoja DETALLE KARDEX con los encabezados del Excel (celda 4)."""
    excel_kardex = pd.ExcelFile(archivo_kardex, engine="openpyxl")
    hoja_kardex = next(
        nombre
        for nombre in excel_kardex.sheet_names
        if nombre.strip().upper() == "DETALLE KARDEX"
    )
    nombres_kardex = {
        "PERIODO": "periodo",
        "CODIGO": "codigo",
        "DESCRIPTOR": "descriptor",
        "STOCK": "stock",
        "COSTO": "costo",
        "VALORIZACION": "valorizacion",
        "FULCOM": "fulcom",
        "UNID CONV": "unid_conv",
        "MESES ANTIG.": "meses_antig",
        "ALERTA ANTIG.": "alerta_antig",
        "DIF. VALORIZACIÓN": "dif_valorizacion",
        "ALERTA STOCK": "alerta_stock",
        "ALERTA COSTO": "alerta_costo",
        "ALERTA CONVERSIÓN": "alerta_conversion",
        "ALERTA DUPLICADO*": "alerta_duplicado",
        "ESTADO GENERAL": "estado_general",
        "LINEA": "linea",
        "NOMBRE LINEA": "nombre_linea",
        "POLITICA CJE AL 30SEP": "politica_cje",
    }
    kardex = pd.read_excel(archivo_kardex, sheet_name=hoja_kardex, engine="openpyxl")
    kardex = kardex.rename(columns=nombres_kardex)
    kardex["periodo"] = periodo
    kardex["codigo"] = kardex["codigo"].astype("string").str.strip()
    kardex = kardex.loc[kardex["codigo"].notna() & kardex["codigo"].ne("")].copy()
    for columna in ["stock", "costo", "valorizacion", "unid_conv", "meses_antig", "dif_valorizacion"]:
        kardex[columna] = pd.to_numeric(kardex[columna], errors="coerce")
    kardex["fulcom"] = excel_a_fecha(kardex["fulcom"])
    return kardex


def armar_tabla(kardex: pd.DataFrame, balanza: pd.DataFrame, periodo: pd.Timestamp) -> pd.DataFrame:
    """Grano del kardex más los totales de la balanza y las fórmulas numéricas (celda 5)."""
    totales_balanza = pd.DataFrame(
        {
            "periodo": [periodo],
            "balanza_inventario_debito": [balanza["inventario_debito"].sum(min_count=1)],
            "balanza_inventario_credito": [balanza["inventario_credito"].sum(min_count=1)],
            "balanza_cuentas": [int(balanza["cuenta"].nunique(dropna=True))],
        }
    )
    tabla = kardex.merge(totales_balanza, on="periodo", how="left")

    # Excel: =+E2*D2
    tabla["valorizacion_calculada"] = tabla["costo"] * tabla["stock"]
    # Excel: =F2-(D2*E2)
    tabla["dif_valorizacion_calculada"] = tabla["valorizacion"] - (tabla["stock"] * tabla["costo"])
    # Excel: =IF(G2="","",MAX(0,(YEAR(EOMONTH(A2,0))-YEAR(G2))*12+MONTH(EOMONTH(A2,0))-MONTH(G2)))
    fin_de_mes = pd.to_datetime(tabla["periodo"]) + pd.offsets.MonthEnd(0)
    compra = pd.to_datetime(tabla["fulcom"], errors="coerce")
    meses = (fin_de_mes.dt.year - compra.dt.year) * 12 + (fin_de_mes.dt.month - compra.dt.month)
    tabla["meses_antig_calculada"] = meses.clip(lower=0)
    tabla.loc[compra.isna(), "meses_antig_calculada"] = pd.NA
    return tabla


def calidad(tabla: pd.DataFrame) -> pd.DataFrame:
    """Proporción de vacíos con DataFrame.isna (celda 6)."""
    faltantes = tabla.isna().mean().sort_values(ascending=False).rename("proporcion_faltante")
    vistos = faltantes.loc[faltantes.gt(0)]
    return vistos.to_frame() if not vistos.empty else faltantes.head(8).to_frame()


def resumen(tabla: pd.DataFrame) -> pd.DataFrame:
    """Resumen numérico con DataFrame.describe (celda 7)."""
    columnas_numericas = [
        "stock",
        "costo",
        "valorizacion",
        "valorizacion_calculada",
        "dif_valorizacion",
        "dif_valorizacion_calculada",
        "meses_antig",
        "meses_antig_calculada",
        "unid_conv",
        "balanza_inventario_debito",
        "balanza_inventario_credito",
        "balanza_cuentas",
    ]
    return tabla[columnas_numericas].describe().T


def calcular_alertas(tabla: pd.DataFrame) -> pd.DataFrame:
    """Cada IF de la hoja DETALLE KARDEX como una serie de pandas (celda 8)."""
    # Excel: =IF(G2="","SIN FECHA",IF(I2>12,"ROJO",IF(I2>6,"ÁMBAR","VERDE")))
    tabla["alerta_antig_calculada"] = "VERDE"
    tabla.loc[tabla["meses_antig"].gt(6), "alerta_antig_calculada"] = "ÁMBAR"
    tabla.loc[tabla["meses_antig"].gt(12), "alerta_antig_calculada"] = "ROJO"
    tabla.loc[tabla["fulcom"].isna(), "alerta_antig_calculada"] = "SIN FECHA"

    # Excel: =IF(D2<0,"NEGATIVO",IF(D2=0,"CERO","OK"))
    tabla["alerta_stock_calculada"] = "OK"
    tabla.loc[tabla["stock"].eq(0), "alerta_stock_calculada"] = "CERO"
    tabla.loc[tabla["stock"].lt(0), "alerta_stock_calculada"] = "NEGATIVO"

    # Excel: =IF(E2<=0,"INVÁLIDO","OK")
    tabla["alerta_costo_calculada"] = "OK"
    tabla.loc[tabla["costo"].le(0) | tabla["costo"].isna(), "alerta_costo_calculada"] = "INVÁLIDO"

    # Excel: =IF(OR(H2="",H2<=0),"INVÁLIDA",IF(H2<>1,"REVISAR","OK"))
    tabla["alerta_conversion_calculada"] = "OK"
    tabla.loc[tabla["unid_conv"].ne(1), "alerta_conversion_calculada"] = "REVISAR"
    tabla.loc[tabla["unid_conv"].isna() | tabla["unid_conv"].le(0), "alerta_conversion_calculada"] = "INVÁLIDA"

    # Excel: =IF(OR(J2="ROJO",L2<>"OK",M2<>"OK",ABS(K2)>1,N2<>"OK",O2<>"OK"),"REVISAR",IF(J2="ÁMBAR","MONITOREAR","OK"))
    revisar = (
        tabla["alerta_antig_calculada"].eq("ROJO")
        | tabla["alerta_stock_calculada"].ne("OK")
        | tabla["alerta_costo_calculada"].ne("OK")
        | tabla["dif_valorizacion"].abs().gt(1)
        | tabla["alerta_conversion_calculada"].ne("OK")
        | tabla["alerta_duplicado"].ne("OK")
    )
    tabla["estado_general_calculado"] = "OK"
    tabla.loc[tabla["alerta_antig_calculada"].eq("ÁMBAR"), "estado_general_calculado"] = "MONITOREAR"
    tabla.loc[revisar, "estado_general_calculado"] = "REVISAR"
    return tabla


def proporcion_numero(calculada: pd.Series, real: pd.Series, tolerancia: float) -> float:
    estimado = pd.to_numeric(calculada, errors="coerce")
    observado = pd.to_numeric(real, errors="coerce")
    ambos = estimado.notna() & observado.notna()
    return float((estimado[ambos] - observado[ambos]).abs().le(tolerancia).mean())


def proporcion_texto(calculada: pd.Series, real: pd.Series) -> float:
    return float((calculada.astype("string") == real.astype("string")).mean())


def verificar(tabla: pd.DataFrame) -> pd.DataFrame:
    """Proporción de filas en que la serie de pandas es igual a la columna del Excel (celda 9)."""
    return pd.DataFrame(
        [
            {
                "columna_excel": "VALORIZACION",
                "formula": "costo * stock",
                "coincidencia": proporcion_numero(
                    tabla["valorizacion_calculada"], tabla["valorizacion"], 1.0
                ),
            },
            {
                "columna_excel": "DIF. VALORIZACIÓN",
                "formula": "valorizacion - stock * costo",
                "coincidencia": proporcion_numero(
                    tabla["dif_valorizacion_calculada"], tabla["dif_valorizacion"], 1.0
                ),
            },
            {
                "columna_excel": "MESES ANTIG.",
                "formula": "meses entre fin de mes del periodo y fulcom",
                "coincidencia": proporcion_numero(
                    tabla["meses_antig_calculada"], tabla["meses_antig"], 0.0
                ),
            },
            {
                "columna_excel": "ALERTA ANTIG.",
                "formula": "IF meses > 12 / > 6",
                "coincidencia": proporcion_texto(
                    tabla["alerta_antig_calculada"], tabla["alerta_antig"]
                ),
            },
            {
                "columna_excel": "ALERTA STOCK",
                "formula": "IF stock < 0 / = 0",
                "coincidencia": proporcion_texto(
                    tabla["alerta_stock_calculada"], tabla["alerta_stock"]
                ),
            },
            {
                "columna_excel": "ALERTA COSTO",
                "formula": "IF costo <= 0",
                "coincidencia": proporcion_texto(
                    tabla["alerta_costo_calculada"], tabla["alerta_costo"]
                ),
            },
            {
                "columna_excel": "ALERTA CONVERSIÓN",
                "formula": "IF unid_conv vacía / distinta de 1",
                "coincidencia": proporcion_texto(
                    tabla["alerta_conversion_calculada"], tabla["alerta_conversion"]
                ),
            },
            {
                "columna_excel": "ESTADO GENERAL",
                "formula": "IF alguna alerta crítica, si no ámbar, si no OK",
                "coincidencia": proporcion_texto(
                    tabla["estado_general_calculado"], tabla["estado_general"]
                ),
            },
        ]
    )


def procesar_mes(
    archivo_balanza: Path, archivo_kardex: Path, periodo: pd.Timestamp
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Corre las celdas en orden para un mes y regresa la tabla con alertas y la verificación."""
    balanza = leer_balanza(archivo_balanza, periodo)
    kardex = leer_kardex(archivo_kardex, periodo)
    tabla = armar_tabla(kardex, balanza, periodo)
    tabla = calcular_alertas(tabla)
    return tabla, verificar(tabla)

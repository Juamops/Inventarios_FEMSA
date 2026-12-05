# Inventarios FEMSA · Alertas de inventario

Automatización de la revisión mensual de inventario a partir de dos reportes: la **balanza** y el **kardex**. Para cada mes, un script de Python lee ambos Excel, recalcula las fórmulas y las alertas de la hoja `DETALLE KARDEX` (antigüedad, stock, costo, conversión y estado general), verifica que el resultado coincida con el Excel y genera una tabla lista para el dashboard de Power BI, donde los resultados se filtran por mes.

```text
balanza + kardex (Excel)  →  scripts/generar_alertas.py  →  alertas_AAAAMM.xlsx / alertas_todos.xlsx  →  dashboard de Power BI
```

## Estructura del repositorio

```text
Inventarios_FEMSA/
├── data/
│   ├── raw/
│   │   └── Inventarios/Dataset/    ← aquí se colocan los Excel (no vienen en el repo, ver «Datos»)
│   │       ├── 01. Balanza/
│   │       └── 02. Kardex/
│   └── processed/
│       └── alertas/                ← salida del script
├── documentation/
│   └── guia_dashboard.md           ← guía de uso del dashboard
├── reports/
│   └── dashboard_alertas.pbix      ← dashboard de Power BI (no se sube al repo, ver «Dashboard»)
├── scripts/
│   ├── alertas_inventario.py       ← funciones: lectura, fórmulas, alertas y verificación
│   ├── generar_alertas.py          ← script ejecutable (línea de comandos)
│   ├── dvc_encrypt.sh              ← cifra un archivo con age
│   └── setup_dvc_remote.sh         ← configura las credenciales del remote de DVC
├── .age/recipients.txt             ← llave pública del equipo (para cifrar)
├── .dvc/                           ← configuración de DVC (remote en DagsHub)
├── pyproject.toml, uv.lock         ← dependencias (uv)
└── README.md
```

## Requisitos

- Python 3.13 (definido en `.python-version`) y [uv](https://docs.astral.sh/uv/) para crear el entorno.
- Para el dashboard: Power BI Desktop (Windows) o una cuenta de Power BI en el navegador ([app.powerbi.com](https://app.powerbi.com)).
- Solo para quien maneje los datos cifrados: [age](https://github.com/FiloSottile/age) y acceso al remote de DVC (ver «Datos»).

## Instalación

```bash
git clone https://github.com/Juamops/Inventarios_FEMSA.git
cd Inventarios_FEMSA
uv sync
```

`uv sync` crea el entorno virtual `.venv/` con las versiones fijadas en `uv.lock`.

Si no se quiere usar uv, el script solo necesita pandas y openpyxl:

```bash
pip install pandas openpyxl
```

En ese caso, los comandos de la sección «Uso» se corren sin el prefijo `uv run`.

## Datos

### Por qué no vienen en el repositorio

Los Excel de balanza y kardex son información interna de FEMSA, así que el repositorio nunca guarda los datos en claro. El equipo los maneja cifrados:

1. Cada archivo se cifra con **age** usando la llave pública del equipo (`.age/recipients.txt`). Solo se puede descifrar con la llave privada (`.age/key.txt`), que está en `.gitignore` y no se comparte en el repositorio.
2. El archivo cifrado (`.age`) se versiona con **DVC** y se guarda en un remote S3 de DagsHub (configurado en `.dvc/config`). En Git solo queda el puntero `.dvc`, que registra el hash y el tamaño del archivo, no su contenido (por ejemplo, `data/raw/data_test.csv.age.dvc`).
3. Las credenciales del remote (token de DagsHub en `.env` y `.dvc/config.local`) tampoco se suben.

### Cómo correrlo con los archivos originales

FEMSA ya cuenta con los archivos originales, así que **no necesita descifrar nada ni acceder al remote de DVC**. Basta con colocar los Excel de balanza y kardex en esta estructura:

```text
data/raw/Inventarios/Dataset/
├── 01. Balanza/   (p. ej. 202603_Balanza.xlsx)
└── 02. Kardex/    (p. ej. INV_Kardex_202603.xlsx)
```

Si se prefiere no copiarlos, el script puede leerlos desde la carpeta donde ya están con la opción `--dataset` (ver «Uso»).

Lo que el código espera de cada archivo:

- **Nombre:** debe incluir el periodo en formato `AAAAMM` (por ejemplo, `202603`). El script empareja balanza y kardex por ese número.
- **Balanza:** una hoja cuyo nombre empiece con `FCV`. Los datos empiezan en la fila 8 (las siete primeras son título y encabezados) y ocupan las columnas A a K.
- **Kardex:** una hoja llamada `DETALLE KARDEX` con los encabezados originales (`PERIODO`, `CODIGO`, `DESCRIPTOR`, `STOCK`, `COSTO`, `VALORIZACION`, `FULCOM`, `UNID CONV`, `MESES ANTIG.`, etc.).

### Para el equipo: descargar o agregar datos cifrados

Se necesita el archivo `.env` con `DVC_DAGSHUB_TOKEN` y, para descifrar, la llave privada en `.age/key.txt`. Los comandos se corren desde la raíz del proyecto.

```bash
# Configurar las credenciales del remote (lee el token de .env)
uv run bash scripts/setup_dvc_remote.sh

# Descargar los archivos cifrados y descifrar uno
uv run dvc pull
age -d -i .age/key.txt -o data/raw/data_test.csv data/raw/data_test.csv.age

# Agregar un archivo nuevo: cifrar, trackear con DVC y subir
uv run bash scripts/dvc_encrypt.sh data/raw/archivo.xlsx    # crea data/raw/archivo.xlsx.age
uv run dvc add data/raw/archivo.xlsx.age
git add data/raw/archivo.xlsx.age.dvc data/raw/.gitignore
git commit -m "Trackear archivo cifrado con DVC"
uv run dvc push
```

Nunca se hace commit del archivo en claro, solo del puntero `.dvc`.

## Uso

Desde la raíz del proyecto:

```bash
# Todos los meses que haya en el dataset
uv run python scripts/generar_alertas.py --todos

# Uno o varios meses (AAAAMM)
uv run python scripts/generar_alertas.py --periodo 202603 202604

# Un par de archivos sueltos (el periodo se toma del nombre del kardex)
uv run python scripts/generar_alertas.py --balanza ruta/202603_Balanza.xlsx --kardex ruta/INV_Kardex_202603.xlsx

# Leer los Excel desde otra carpeta
uv run python scripts/generar_alertas.py --todos --dataset "ruta/a/Inventarios/Dataset"

# Salida en CSV en lugar de Excel
uv run python scripts/generar_alertas.py --todos --formato csv
```

| Opción | Descripción |
|---|---|
| `--todos` | Procesa todos los meses que tengan kardex en `02. Kardex`. |
| `--periodo AAAAMM …` | Procesa los meses indicados. Junto con `--balanza` y `--kardex`, indica el periodo de esos archivos (si se omite, se toma del nombre del kardex). |
| `--balanza` / `--kardex` | Procesa un par de archivos sueltos; siempre van juntos. |
| `--dataset` | Carpeta con `01. Balanza` y `02. Kardex`. Por defecto, `data/raw/Inventarios/Dataset`. |
| `--salida` | Carpeta de salida. Por defecto, `data/processed/alertas`. |
| `--formato` | `xlsx` (por defecto) o `csv`. |

### Qué genera

En la carpeta de salida, por cada mes:

- `alertas_AAAAMM.xlsx`, con cuatro hojas:
  - `alertas`: una fila por material del kardex con sus columnas originales, los totales de la balanza del mes, las fórmulas recalculadas y las alertas calculadas.
  - `verificacion`: proporción de filas en que lo calculado coincide con la columna original del Excel (`VALORIZACION`, `DIF. VALORIZACIÓN`, `MESES ANTIG.`, `ALERTA ANTIG.`, `ALERTA STOCK`, `ALERTA COSTO`, `ALERTA CONVERSIÓN` y `ESTADO GENERAL`). En los montos se tolera una diferencia de hasta 1.
  - `calidad`: proporción de valores vacíos en las columnas que tienen vacíos.
  - `resumen`: estadísticos descriptivos de las columnas numéricas.
- Con `--formato csv`: `alertas_AAAAMM.csv` y `verificacion_AAAAMM.csv` (UTF-8 con BOM, para que Excel lea bien los acentos).

Si se procesan dos o más meses, además se genera `alertas_todos.xlsx` (o `.csv`) con todos los meses juntos. En la terminal se imprime, por mes, qué archivos se usaron, cuántas filas salieron y la tabla de verificación.

### Columnas calculadas y reglas de alerta

Las reglas replican las fórmulas de la hoja `DETALLE KARDEX`:

| Columna | Regla |
|---|---|
| `valorizacion_calculada` | costo × stock |
| `dif_valorizacion_calculada` | valorización − stock × costo |
| `meses_antig_calculada` | meses entre la fecha de última compra (`FULCOM`) y el fin de mes del periodo (mínimo 0) |
| `alerta_antig_calculada` | `SIN FECHA` si no hay `FULCOM`; `ROJO` si `MESES ANTIG.` > 12; `ÁMBAR` si > 6; si no, `VERDE` |
| `alerta_stock_calculada` | `NEGATIVO` si stock < 0; `CERO` si stock = 0; si no, `OK` |
| `alerta_costo_calculada` | `INVÁLIDO` si el costo es ≤ 0 o está vacío; si no, `OK` |
| `alerta_conversion_calculada` | `INVÁLIDA` si `UNID CONV` está vacía o es ≤ 0; `REVISAR` si es distinta de 1; si no, `OK` |
| `estado_general_calculado` | `REVISAR` si la antigüedad es `ROJO`, si stock, costo, conversión o duplicado no están en `OK`, o si el valor absoluto de `DIF. VALORIZACIÓN` es mayor que 1; `MONITOREAR` si la antigüedad es `ÁMBAR`; si no, `OK` |

La alerta de duplicados (`alerta_duplicado`) se toma tal cual de la columna `ALERTA DUPLICADO*` del kardex; no se recalcula.

## Dashboard

`reports/dashboard_alertas.pbix` tiene seis páginas:

1. **Resumen ejecutivo:** valorización total, número de materiales, % a revisar y valor en riesgo, con la tendencia mensual.
2. **Valorización:** valorización por línea de materiales, tendencia y conciliación contra la balanza.
3. **Antigüedad:** inventario por nivel de antigüedad y materiales inmovilizados (ROJO) de mayor valor.
4. **Calidad de datos:** cuántos materiales tienen cada tipo de alerta y en qué líneas se concentran.
5. **Detalle a revisar:** lista de materiales en estado REVISAR con su motivo principal.
6. **Diagrama de estados:** transiciones de los materiales entre estados de un mes a otro, analizadas como cadena de Markov, con una proyección a agosto de 2026.

El archivo ya incluye los datos de enero a julio de 2026, así que se puede abrir y explorar sin preparar nada. Por esa misma razón no se sube a este repositorio, que es público: se comparte por separado y por un canal privado. Para actualizarlo, el dashboard lee un CSV consolidado cuya ruta se define con el parámetro `RutaCSV`. Cómo abrirlo, cómo actualizarlo, cómo usar los filtros y qué muestra cada visual está en [documentation/guia_dashboard.md](documentation/guia_dashboard.md).

## Equipo

Proyecto del curso Optimización estocástica (MA2004B, grupo 601) del Tecnológico de Monterrey, desarrollado para FEMSA.

- Pablo González
- Eduardo Medina Meza
- Angelo Dayvis Farfán Torres
- Juan Pedro Enríquez Ruiz Velasco

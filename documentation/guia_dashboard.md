# Guía del dashboard de alertas de inventario

Esta guía explica cómo abrir, usar y actualizar `reports/dashboard_alertas.pbix` y qué muestra cada página. Las reglas con las que se calculan las alertas (antigüedad, stock, costo, conversión y estado general) están en el [README](../README.md#columnas-calculadas-y-reglas-de-alerta).

## Abrir el dashboard

- **Power BI Desktop (Windows):** abrir el archivo `.pbix` directamente.
- **Power BI en el navegador (cualquier sistema, incluida Mac):** entrar a [app.powerbi.com](https://app.powerbi.com), abrir un área de trabajo y cargar el `.pbix` desde el equipo. El informe queda publicado en esa área de trabajo.

El `.pbix` trae una copia de los datos con los que se construyó (enero a julio de 2026, modelo importado), así que se puede explorar sin preparar nada. Eso también significa que el archivo contiene la información de inventario: debe tratarse con la misma confidencialidad que los Excel originales.

## De dónde salen los datos

La consulta `alertas_todos` de Power Query lee un CSV consolidado con todos los meses. La ruta de ese CSV se guarda en el parámetro `RutaCSV`, que conserva la ruta de la computadora donde se armó el dashboard, así que hay que cambiarlo antes de actualizar. A partir de esa tabla, el modelo calcula en DAX la columna `Motivo principal`, las tablas de la cadena de Markov (`EstadosMensuales` y `TransicionesMarkov`) y todas las medidas.

### Actualizar con meses nuevos

1. Generar el CSV consolidado con todos los meses, incluidos los nuevos.
2. En Power BI Desktop, ir a Inicio → Transformar datos → Editar parámetros y escribir en `RutaCSV` la ruta completa del CSV.
3. Ir a Inicio → Actualizar.

Como el origen es un archivo local, la actualización se hace en Power BI Desktop; para actualizar desde el servicio en línea haría falta configurar una puerta de enlace (gateway). Si `RutaCSV` vale exactamente `C:\Inventario\alertas_todos.csv`, la consulta regresa la tabla vacía a propósito (funciona como plantilla), así que para cargar datos hay que usar otra ruta.

El CSV debe estar separado por comas, en UTF-8 y con fila de encabezados, con fechas como `2026-01-01` y decimales con punto. Debe traer estas 33 columnas; si falta alguna, la actualización marca error:

```text
periodo, codigo, descriptor, stock, costo, valorizacion, fulcom, unid_conv,
alerta_duplicado, linea, nombre_linea, politica_cje, balanza_inventario_debito,
balanza_inventario_credito, balanza_cuentas, saldo_gl_existencias, recetario,
existencia_conciliable, dif_conciliacion, estado_conciliacion, tc_clp_mxn,
valorizacion_mxn, meses_antig_calculada, alerta_antig_calculada,
alerta_fulcom_calculada, dias_antig_calculada, alerta_antig_dias_calculada,
riesgo_politica_calculado, alerta_stock_calculada, alerta_costo_calculada,
alerta_conversion_calculada, alerta_duplicado_calculada, estado_general_calculado
```

Las páginas 1 a 5 toman automáticamente todos los meses que traiga el CSV. La página 6, en cambio, tiene fijo el horizonte de enero a julio de 2026 con la proyección a agosto de 2026: las tablas `PeriodosOrigen`, `PeriodosDestino` y `PeriodosMarkov` y las medidas `OK inicial`, `MONITOREAR inicial`, `REVISAR inicial`, `Tipo de analisis`, `Total transiciones grafico` y `Titulo Markov dinamico` usan esas fechas, así que para incluir meses nuevos hay que ajustarlas.

## Navegación y filtros generales

Se navega entre las seis páginas con la lista de páginas de Power BI. Todas las páginas tienen arriba una tarjeta de encabezado y, a la derecha, sus filtros.

- **Periodo** (páginas 1 a 5): lista desplegable para elegir el mes; es de selección única. Está sincronizado entre las páginas 1 a 5, así que el mes elegido se mantiene al cambiar de página. El encabezado muestra «Inventario — » seguido del mes; si no hay un mes seleccionado, dice «Inventario — Todo» y las cifras suman todos los meses.
- **Moneda** (páginas 1 a 3): botones para ver los montos en CLP o en MXN. Siempre hay una opción seleccionada y la elección se comparte entre esas tres páginas. La conversión usa el tipo de cambio CLP→MXN de cada mes que trae el CSV (`tc_clp_mxn`): la valorización en MXN sale de la columna `valorizacion_mxn` y los montos de la conciliación se multiplican por ese tipo de cambio. Las tablas de detalle de las páginas 3 y 5 muestran la valorización original en CLP.
- **Filtrado cruzado:** al hacer clic en una barra, un segmento de la dona o una fila de tabla, el resto de los visuales de la página se filtra con esa selección; un segundo clic la quita.
- **Panel de filtros:** está contraído del lado derecho y se puede abrir para ver o ajustar los filtros.

Los montos de las tarjetas y las etiquetas de las barras de valorización se muestran en millones. Colores usados en las páginas 1 y 3:

| Color | Estado general | Antigüedad |
|---|---|---|
| Verde | OK | VERDE (6 meses o menos) |
| Ámbar | MONITOREAR | ÁMBAR (más de 6 y hasta 12 meses) |
| Rojo | REVISAR | ROJO (más de 12 meses) |

## Páginas

### 1 · Resumen ejecutivo

Foto general del inventario en el mes seleccionado.

| Visual | Qué muestra |
|---|---|
| Valorización total | Suma de la valorización de todos los materiales del mes, en la moneda elegida. |
| N° de materiales | Número de códigos distintos en el kardex del mes. |
| % a revisar | Materiales en estado REVISAR entre el total de materiales. |
| Valor en riesgo | Valorización de los materiales en estado REVISAR. |
| Top 3 valorización por línea | Las tres líneas de materiales con mayor valorización en el mes. |
| Estado general · materiales | Dona con el número de materiales en OK, MONITOREAR y REVISAR. |
| Tendencia mensual | Valorización total mes a mes. No responde al filtro Periodo: siempre muestra todos los meses. |

### 2 · Valorización

Cómo se reparte el valor del inventario y si cuadra con la contabilidad.

| Visual | Qué muestra |
|---|---|
| Valorización por línea · CLP millones | Todas las líneas de materiales, de mayor a menor valorización. |
| Tendencia mensual · CLP | Valorización total mes a mes (todos los meses, igual que en la página 1). |
| Matriz de conciliación (abajo a la derecha) | Para el mes seleccionado: **Saldo GL existencias** (saldo contable de existencias), **Existencia conciliable**, **Diferencia conciliación** (existencia conciliable menos saldo GL) y **Estado conciliación**: CONCILIADO si la diferencia es a lo más el 0.1 % del saldo, DIFERENCIA si es mayor y SIN DATOS si falta alguno de los dos montos. Ambos montos vienen en el CSV, un valor por mes. |

### 3 · Antigüedad

Sirve para ubicar inventario inmovilizado, es decir, materiales sin compras recientes.

| Visual | Qué muestra |
|---|---|
| Materiales por antigüedad y mes | Número de materiales en cada nivel de antigüedad (VERDE, ÁMBAR, ROJO y SIN FECHA) mes a mes. No responde al filtro Periodo: muestra todos los meses. |
| Valorización por antigüedad | Valor del inventario en cada nivel de antigüedad en el mes seleccionado. |
| Valor inmovilizado (ROJO) | Valorización de los materiales con antigüedad ROJO (más de 12 meses). |
| % valor inmovilizado | Valor inmovilizado entre la valorización total. |
| Materiales ROJO de mayor valor | Materiales en ROJO ordenados de mayor a menor valorización, con código, descripción, línea, meses de antigüedad y valorización. |

### 4 · Calidad de datos

Qué tipo de problema aparece en el mes y en qué líneas de materiales se concentra. Esta página solo usa el filtro Periodo. Cada tarjeta cuenta materiales (códigos distintos):

| Visual | Qué muestra |
|---|---|
| Antigüedad ROJO | Materiales con antigüedad ROJO (más de 12 meses). |
| Stock con problema | Materiales con alerta de stock distinta de OK (NEGATIVO o CERO). |
| Costo inválido | Materiales con alerta de costo INVÁLIDO. |
| Conversión con alerta | Materiales con alerta de conversión distinta de OK (REVISAR o INVÁLIDA). |
| Duplicados | Materiales cuya alerta de duplicado del kardex es distinta de OK. |
| Dónde se concentran los problemas | Las mismas cinco alertas desglosadas por línea de materiales. |

### 5 · Detalle a revisar

Lista de trabajo con los materiales en estado REVISAR del mes, ordenados de mayor a menor valorización. Las columnas son código, descripción, línea, stock, costo, valorización, meses de antigüedad, estado general, **Motivo principal** y el resultado de cada alerta: antigüedad, stock, costo, conversión y duplicado. La tabla se puede reordenar haciendo clic en el encabezado de cualquier columna.

`Motivo principal` muestra la primera alerta que aplique en este orden: Antigüedad ROJO, Stock negativo, Stock cero, Costo inválido, Conversión y Duplicado. Si ninguna aplica, aparece «—».

### 6 · Diagrama de estados

Analiza cómo cambian los materiales de estado de un mes al siguiente con un enfoque de cadena de Markov. Cada mes, cada material tiene un estado general (OK, MONITOREAR o REVISAR), y una transición es el paso de su estado en un mes al del mes siguiente; solo cuentan los materiales que aparecen en ambos meses. OK es el mejor estado y REVISAR el peor: pasar a un estado mejor es **mejora**, pasar a uno peor es **deterioro** y quedarse igual es **permanencia**.

Esta página tiene filtros propios, distintos de los de las páginas 1 a 5:

- **Periodo de origen** (selección única) define qué se analiza:
  - Sin selección: todas las transiciones de enero a julio de 2026 juntas; el encabezado dice «Enero - Julio 2026».
  - Enero a junio: las transiciones de ese mes al siguiente; el encabezado muestra, por ejemplo, «marzo → abril 2026».
  - Julio: proyección a agosto de 2026, que aplica las probabilidades de transición de todo el periodo histórico a la distribución de estados de julio.
- **Línea de materiales:** limita el análisis a una línea y acota la lista de SKU.
- **SKU:** uno o varios materiales específicos (incluye «Seleccionar todo»).

| Visual | Qué muestra |
|---|---|
| Total transiciones | Número de transiciones en la selección. En la proyección, número de materiales de julio que se proyectan. |
| Probabilidad mejora / permanencia / deterioro | Proporción de transiciones de cada tipo. En la proyección, la proporción esperada para agosto. |
| Persistencia crítica | Probabilidad de que un material en REVISAR siga en REVISAR al mes siguiente. |
| Diagrama de estados | Los tres estados (OK en verde, MONITOREAR en ámbar y REVISAR en rojo) con las nueve probabilidades de transición; aparece «N/D» donde no hay datos. |
| Matriz de transición (a la derecha del diagrama) | Filas: estado de origen; columnas: estado de destino. Cada celda es la probabilidad de pasar del estado de la fila al de la columna, así que cada fila suma 100 %. |
| Tabla de transiciones (debajo de la matriz) | Combinaciones de periodo, estado inicial y estado final presentes en los datos. Al hacer clic en una fila, las listas de Línea y SKU se acotan a los materiales que hicieron esa transición. Con la tabla seleccionada, el panel de filtros permite filtrar por Estado inicial y Estado final. |
| Tipos de transición por periodo (abajo) | Para cada mes de destino, la proporción de mejora, permanencia y deterioro (columnas al 100 %): de febrero a julio es lo observado y agosto es lo proyectado. Con un periodo de origen seleccionado, solo muestra esa transición. |

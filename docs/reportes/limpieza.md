# Reporte de limpieza de datos de práctica (M9)

Se ejecutó el módulo M9 sobre los cinco CSV de `datos/practica/`.

```bash
python -m pip install -r analitica/limpieza/requirements.txt
python -m analitica.limpieza.src.limpieza datos/practica /tmp/robotin-m9
```

`/tmp/robotin-m9/calidad.json` contiene los nulos por columna, conteos por
regla e identificadores y fila de origen de **todos los descartes**. Los cambios
siguientes corresponden a la muestra del repositorio. El mismo comando genera
un reporte independiente para cada nueva entrada.

| Tabla | Filas antes → después | Nulos antes → después | Duplicados exactos retirados | Duplicados lógicos retirados |
|---|---:|---:|---:|---:|
| Cliente | 124 → 120 | 27 → 25 | 0 | 4 |
| Sucursal | 4 → 4 | 0 → 0 | 0 | 0 |
| Producto | 20 → 19 | 0 → 0 | 1 | 0 |
| Venta | 6 160 → 6 047 | 2 495 → 2 275 | 60 | 0 |
| Detalle de venta | 8 942 → 8 740 | 0 → 0 | 80 | 0 |

## Correcciones y descartes

- **Clientes.** Los cuatro registros adicionales repetían un identificador. Se conservó la fila más completa. Se normalizaron 36 fechas de nacimiento y la afiliación a lealtad. Quedaron 10 correos y 15 municipios desconocidos porque son datos opcionales y no hay evidencia para imputarlos.
- **Sucursal.** Los cuatro registros se conservaron. En ventas, las 53 filas sin sucursal se descartaron porque no se pueden atribuir a una ubicación con evidencia.
- **Producto.** Se quitó una copia exacta. Se reconstruyó un precio de catálogo inválido con un precio unitario positivo coincidente en varias ventas. Ocho filas cambiaron de nombre de laboratorio al consolidar variantes de escritura. Ningún nombre de producto cambió en esta muestra.
- **Ventas.** Se retiraron 60 copias exactas y 53 ventas sin sucursal. Se normalizaron 1 484 fechas y se reconstruyeron 125 totales a partir de sus líneas completas, incluidas cantidades y descuentos. Los 2 275 clientes no identificados se conservaron como ventas anónimas para que sigan contando en las series y las canastas.
- **Detalle.** Se retiraron 80 copias exactas, 48 líneas con cantidades inválidas y 74 líneas cuya venta ya no está presente. La regla Q3 + 3 × RIC marcó 36 cantidades y 657 precios altos entre las líneas evaluadas antes del filtro de ventas. Se conservaron los atípicos válidos según el esquema porque la distribución sola no demuestra que sean errores.

Las reglas de fecha convierten formatos identificados a ISO. Una fecha imposible
obligatoria excluye la fila y un nacimiento inválido queda nulo. En esta muestra
se normalizaron formatos y ninguna fecha se marcó como imposible. La deduplicación
lógica de ventas exige cliente identificado y coincidencia de sucursal, fecha,
total y canasta completa para preservar compras independientes.

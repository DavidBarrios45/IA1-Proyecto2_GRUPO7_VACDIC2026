# Limpieza de datos (M9)

M9 ofrece una CLI para los cinco CSV del tutor y la API
`limpiar_tablas(tablas)` para los notebooks. El destino recibe las tablas
normalizadas y `calidad.json` con el perfil antes/después y los descartes
por tabla, clave y fila de origen.

El módulo expone `limpiar_tablas` de `analitica.limpieza.src.limpieza`. Recibe cinco DataFrames por nombre (`cliente`, `sucursal`, `producto`, `venta`, `detalle_venta`) y devuelve los DataFrames limpios y el reporte sin modificar las entradas.

- Conserva clientes anónimos y nulos opcionales. Para datos obligatorios, excluye filas irrecuperables. Reconstruye importes de venta ausentes o negativos solo con detalle completo y precio de catálogo inválido solo cuando coincide en dos o más tickets.
- Descarta copias exactas. Consolida clientes por ID, prefiriendo la fila más completa. Deduplica ventas con cliente identificado, sucursal, fecha, total y canasta completa iguales. Conserva ventas anónimas con distinto ID y excluye claves en conflicto de las otras tablas.
- Unifica fechas ISO y formatos locales día/mes/año. Usa la fecha de registro como referencia de siglo en nacimientos con año corto, conserva los nacimientos desconocidos como nulos y excluye ventas sin fecha válida.
- Excluye valores que violan reglas del negocio, como cantidad no positiva, descuento fuera de 0–100 y costo de catálogo no positivo. Cuenta valores altos de cantidad y precio por encima de Q3 + 3 × RIC, cuando el RIC es positivo. Los conserva porque pueden representar ventas válidas.
- Unifica nombres equivalentes por mayúsculas, tildes y espacios. Para laboratorios compara además sin sufijos societarios comunes. Acota la equivalencia de productos por laboratorio, principio activo y presentación.

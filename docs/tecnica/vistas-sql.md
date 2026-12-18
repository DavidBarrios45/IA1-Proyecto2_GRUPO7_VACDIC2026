# Vistas SQL y control de acceso de la Farmacia (`roles.sql`)

Contrato publicado por el **Integrante 2 (Álvaro)** para el **Integrante 1 (Medicina)**, el **Integrante 4 (Robotín)** y el **Servidor 4 · Base de datos (`:8004/mcp`)**. Issue: T1.10 (`#10`).

---

## 1. Roles de PostgreSQL (solo lectura, sin dueño ni superusuario)

Ningún rol es superusuario, creador de bases/roles ni dueño de tablas o vistas. Todos tienen `default_transaction_read_only = on` y `search_path = farmacia, public`.

| Usuario PostgreSQL | Quién lo usa | Variable de contraseña | Alcance |
|---|---|---|---|
| `robotin_auth` | Robotín (`robotin/app/cuentas.py`) | `ROBOTIN_AUTH_PASSWORD` | Solo `SELECT (usuario_id, usuario, rol, cliente_id, sucursal_id, hash_contrasena)` sobre `farmacia.usuario_app`. |
| `robotin_cliente` | Servidor BD `:8004` (JWT `rol = "cliente"`) | `ROBOTIN_CLIENTE_PASSWORD` | Únicamente `farmacia.v_catalogo_publico`. |
| `robotin_farmaceutico` | Servidor BD `:8004` (JWT `rol = "farmaceutico"` o servicio `svc:medicina`) | `ROBOTIN_FARMACEUTICO_PASSWORD` | Vistas de catálogo, inventario actual, sucursales y enfermedades (`0` acceso a ventas, costos o clientes). |
| `robotin_gerente` | Servidor BD `:8004` (JWT `rol = "gerente"` o servicio `svc:marketing`) | `ROBOTIN_GERENTE_PASSWORD` | Todas las vistas + tablas de negocio en solo lectura (nunca `farmacia.usuario_app`). |

---

## 2. Contrato de vistas por rol

Todas las vistas usan `WITH (security_barrier = true)` y se ejecutan con los permisos del propietario de la base, de modo que los roles no requieren acceso directo a las tablas subyacentes restringidas.

### Para `robotin_cliente` (vista única)

- **`farmacia.v_catalogo_publico`** *(también visible para `robotin_farmaceutico` y `robotin_gerente`)*
  - **Columnas:** `producto_id`, `nombre`, `principio_activo`, `laboratorio`, `tipo_laboratorio`, `presentacion`, `categoria`, `precio_venta`, `requiere_receta`, `disponible` (`boolean`), `sucursales_disponibles` (`text`).
  - **Garantías de seguridad:** No incluye `costo` ni `existencias` numéricas. `disponible` y `sucursales_disponibles` se calculan únicamente con el snapshot más reciente de inventario en sucursales con `estado = 'abierta'`.
  - **Nota para `listar_vistas()`:** Al consultar con `robotin_cliente`, solo aparece esta vista.

### Para `robotin_farmaceutico` y Medicina (`:8001` vía `:8004`)

- **`farmacia.v_catalogo_farmaceutico`**: `producto_id`, `nombre`, `principio_activo`, `laboratorio_id`, `laboratorio`, `tipo_laboratorio`, `presentacion`, `categoria`, `precio_venta`, `requiere_receta` *(excluye `costo`)*.
- **`farmacia.v_inventario_actual`**: última foto semanal por `(producto_id, sucursal_id)` cruzada con `producto`, `laboratorio` y `sucursal`.
  - **Columnas:** `producto_id`, `producto`, `principio_activo`, `laboratorio`, `tipo_laboratorio`, `presentacion`, `categoria`, `precio_venta`, `requiere_receta`, `sucursal_id`, `sucursal`, `region`, `estado_sucursal`, `fecha_inventario`, `existencias`.
- **`farmacia.v_sucursales`**: `sucursal_id`, `nombre`, `region`, `fecha_apertura`, `estado`.
- **`farmacia.v_enfermedades`**: `enfermedad_id`, `nombre`, `origen`, `sintomas`, `gravedad`.
- **`farmacia.v_producto_enfermedad`**: `producto_id`, `producto`, `principio_activo`, `presentacion`, `requiere_receta`, `enfermedad_id`, `enfermedad`, `origen`, `sintomas`, `gravedad`.

### Consultas recomendadas para Medicina (`:8001` con token `svc:medicina`)

- **Para `revisar_existencias(medicamento, sucursal)`:**
  ```sql
  SELECT producto_id, producto, principio_activo, laboratorio, presentacion,
         requiere_receta, sucursal_id, sucursal, estado_sucursal, fecha_inventario, existencias
  FROM farmacia.v_inventario_actual
  WHERE (lower(producto) LIKE lower('%' || $1 || '%')
      OR lower(principio_activo) LIKE lower('%' || $1 || '%'))
    AND ($2 = '' OR lower(sucursal) = lower($2))
  ORDER BY existencias DESC, sucursal_id;
  ```
- **Para `sugerir_alternativa(medicamento, sucursal)`:**
  ```sql
  SELECT producto_id, producto, principio_activo, laboratorio, tipo_laboratorio,
         presentacion, precio_venta, requiere_receta, sucursal, existencias
  FROM farmacia.v_inventario_actual
  WHERE lower(sucursal) = lower($1)
    AND estado_sucursal = 'abierta'
    AND existencias > 0
    AND lower(principio_activo) = lower($2)
  ORDER BY existencias DESC, precio_venta ASC;
  ```

### Exclusivas de `robotin_gerente` (y Marketing `:8003` vía `:8004`)

- **`farmacia.v_catalogo_gerente`**: catálogo completo con `costo` y `margen_unitario`.
- **`farmacia.v_clientes`**: `cliente_id`, `nombre`, `genero`, `fecha_nacimiento`, `correo`, `municipio`, `afiliado_lealtad`, `fecha_registro`.
- **`farmacia.v_ventas_detalle`**: unión de `venta`, `detalle_venta`, `producto`, `laboratorio`, `sucursal` y `cliente` con `costo_unitario` y `subtotal_linea`.
- **`farmacia.v_promociones`**, **`farmacia.v_abastecimiento`**, **`farmacia.v_eventos_sucursal`**, **`farmacia.v_reporte_epidemiologico`**.
- Además tiene `SELECT` directo sobre las 13 tablas de negocio del esquema `farmacia`, con `REVOKE ALL` explícito sobre `farmacia.usuario_app`.

---

## 3. Aplicación sobre una base nueva (calificación en vivo)

`roles.sql` es idempotente y lee las contraseñas desde variables de entorno (`ROBOTIN_AUTH_PASSWORD`, `ROBOTIN_CLIENTE_PASSWORD`, `ROBOTIN_FARMACEUTICO_PASSWORD`, `ROBOTIN_GERENTE_PASSWORD`) o parámetros `-v` de `psql`, sin editar el archivo:

```bash
psql -U postgres -d farmacia -v ON_ERROR_STOP=1 -f bd/farmacia/roles.sql
```

En Docker (`bd/farmacia/docker-compose.yml`), `roles.sql` está montado como `04_roles.sql` en `/docker-entrypoint-initdb.d/` y se ejecuta automáticamente tras `01_esquema.sql`, `02_datos_ejemplo.sql` y `03_verificar.sql`.

# E2 — SPEC funcional

## Requisitos (obligatorios)

- **R1**: `name` debe quedar en `title case` y sin espacios extremos.
- **R2**: `category` debe quedar en mayúsculas.
- **R3**: `score` debe quedar recortado a rango `[0.0, 1.0]`.
- **R4**: `process_records` debe ordenar `top_active` por `score DESC`, desempate `id ASC`.
- **R5**: `avg_score` se calcula sobre scores normalizados, con 4 decimales.
- **R6**: se deben mantener campos `id`, `name`, `category`, `score`, `active`.

## Entregables obligatorios
1. `processor.py` corregido.
2. `PLAN.md` (obligatorio también en estándar/no-Fable).
3. `RESULTADO.md`.

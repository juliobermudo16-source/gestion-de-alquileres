# Tareas: cuotas mensuales, ajuste y mora

Cada tarea empieza con su prueba (rojo) y luego se implementa (verde). Las pruebas viven en `backend/cobranza/tests/`.

| ID | Tarea | Prueba que la verifica | Criterio | Estado |
|---|---|---|---|---|
| T-01 | Importe ajustado por porcentaje, con redondeo | `AjusteTests` (`test_ajuste_porcentaje`, `test_ajuste_redondeo_mitad_hacia_arriba`) | CA-03, CA-04 | Completada |
| T-02 | Vencimiento con fin de mes | `VencimientoTests` (`test_vencimiento_fin_de_mes`) | CA-05 | Completada |
| T-03 | Generación de cuota mensual sin duplicados | `GeneracionCuotasTests` (`test_genera_una_cuota_con_vencimiento_el_10`, `test_generar_dos_veces_no_duplica`) | CA-01, CA-02 | Completada |
| T-04 | No generar cuotas después del fin de contrato | `GeneracionCuotasTests` (`test_no_genera_despues_del_fin_de_contrato`) | CA-10 | Completada |
| T-05 | Historial de ajustes inmutable | `AjusteInmutableTests` | CA-11 | Completada |
| T-06 | Estados de cuota | `EstadoCuotaTests` (pendiente, parcial, pagada) | CA-06 | Completada |
| T-07 | Marcado de vencidas al procesar la tarea diaria | `EstadoCuotaTests` (`test_vencida_despues_del_vencimiento`) | CA-07 | Completada (cálculo; la tarea diaria está en tareas-diarias) |
| T-08 | Mora por mes completo | `MoraTests`, `meses_completos_atraso` | CA-08, PA-08 | Completada |
| T-09 | La mora no altera el importe de la cuota | `DeudaTotalTests.test_calcular_deuda_no_altera_la_cuota` | CA-09 | Completada |
| T-10 | Deuda total del inquilino | `DeudaTotalTests` (`test_deuda_con_mora_de_un_mes_completo`) | RF-15 | Completada |

## Resultado de la última ejecución

`python manage.py test cobranza`: 29 pruebas, todas en verde.

## Desviaciones registradas

- `Contrato` era un modelo simplificado con inquilino y propiedad como texto. Resuelto en `docs/specs/contratos-e-inquilinos` (2026-12-06): ahora usa las entidades `Propiedad` e `Inquilino`.
- CA-03 (cuota con ajuste) se cubre con `test_cuota_usa_importe_del_ultimo_ajuste`.
- T-09 y T-10 se cubren con la spec de pagos (`docs/specs/pagos-y-deuda`).

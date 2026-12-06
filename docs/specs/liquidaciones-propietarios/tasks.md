# Tareas: liquidaciones a propietarios

| ID | Tarea | Prueba | Criterio | Estado |
|---|---|---|---|---|
| L-01 | Honorarios en el contrato, con validación 0–100 | `ContratoHonorariosTests.test_rechaza_fuera_de_rango` | CA-L10 | Completada |
| L-02 | Gasto por propiedad y fecha | `CobradoYGastosTests.test_gasto_solo_en_su_mes` | CA-L03 | Completada |
| L-03 | Cobrado del mes solo con pagos confirmados | `CobradoYGastosTests.test_solo_pagos_confirmados` | CA-L01 | Completada |
| L-04 | Honorarios por contrato con redondeo | `CalculoTests.test_honorarios_por_contrato` | CA-L02 | Completada |
| L-05 | Caso de referencia completo | `CalculoTests.test_caso_de_referencia` | CA-L04 | Completada |
| L-06 | Generación y recálculo en borrador | `GeneracionTests.test_recalcula_borrador_sin_duplicar` | CA-L05 | Completada |
| L-07 | Inmutabilidad tras aprobar | `EstadosTests.test_aprobada_no_se_modifica` | CA-L06 | Completada |
| L-08 | Visibilidad solo al publicar | `EstadosTests.test_visible_solo_publicada` | CA-L07 | Completada |
| L-09 | Transiciones válidas | `EstadosTests.test_transiciones` | CA-L08 | Completada |
| L-10 | Mes sin movimientos | `GeneracionTests.test_mes_sin_movimientos` | CA-L09 | Completada |

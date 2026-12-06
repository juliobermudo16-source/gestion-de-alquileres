# Tareas: portal del inquilino

| ID | Tarea | Prueba | Criterio | Estado |
|---|---|---|---|---|
| I-01 | Pantalla de ingreso y acceso protegido | `AccesoTests.test_sin_sesion_redirige`, `test_sin_inquilino_403` | CA-I01, CA-I02 | Completada |
| I-02 | Inicio con saldo y cuotas propias | `InicioTests.test_muestra_saldo_y_cuotas_propias`, `test_muestra_cuenta_bancaria` | CA-I03, CA-I04 | Completada |
| I-03 | Reporte de transferencia sin tocar saldo | `ReportarTests.test_crea_reportado_sin_cambiar_saldo` | CA-I05 | Completada |
| I-04 | Aislamiento al reportar | `ReportarTests.test_contrato_ajeno_404` | CA-I06 | Completada |
| I-05 | Validación de importe | `ReportarTests.test_rechaza_importe_no_positivo` | CA-I07 | Completada |
| I-06 | Número de operación repetido | `ReportarTests.test_operacion_repetida` | CA-I08 | Completada |
| I-07 | Mis pagos propios | `AislamientoTests.test_mis_pagos_solo_propios` | CA-I09 | Completada |
| I-08 | Mis reclamos propios | `AislamientoTests.test_mis_reclamos_solo_propios` | CA-I10 | Completada |
| I-09 | Crear reclamo desde el portal | `ReclamoPortalTests.test_crea_reclamo_nuevo` | CA-I11 | Completada |

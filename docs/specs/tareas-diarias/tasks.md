# Tareas: tarea diaria y endpoint

| ID | Tarea | Prueba | Criterio | Estado |
|---|---|---|---|---|
| D-01 | Estado almacenado de cuota y marcado de vencidas | `TareaDiariaTests.test_marca_vencida_al_dia_siguiente` | CA-T01 | Completada |
| D-02 | Generación de cuotas del mes en la tarea | `TareaDiariaTests.test_genera_cuotas_del_mes` | CA-T02 | Completada |
| D-03 | Una sola ejecución por fecha | `TareaDiariaTests.test_no_repite_el_mismo_dia` | CA-T03 | Completada |
| D-04 | Autenticación por token | `EndpointTests.test_sin_token_401`, `test_token_incorrecto_401` | CA-T04 | Completada |
| D-05 | Solo POST | `EndpointTests.test_get_405` | CA-T05 | Completada |
| D-06 | Respuesta JSON con token válido | `EndpointTests.test_token_valido_200` | CA-T06 | Completada |

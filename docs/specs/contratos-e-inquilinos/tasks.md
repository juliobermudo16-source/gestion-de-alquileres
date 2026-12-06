# Tareas: contratos, propiedades e inquilinos

| ID | Tarea | Prueba | Criterio | Estado |
|---|---|---|---|---|
| C-01 | Modelos `Propietario`, `Propiedad`, `Inquilino` | `InquilinoTests.test_documento_unico_entre_activos`, `PropiedadTests.test_requiere_propietario` | CA-C01, CA-C03 | Completada |
| C-02 | Documento libre al dar de baja | `InquilinoTests.test_documento_libre_tras_baja` | CA-C02 | Completada |
| C-03 | Contrato con FK a propiedad e inquilino | `ContratoTests.test_fin_posterior_a_inicio` | CA-C04 | Completada |
| C-04 | Sin solapamiento en la misma propiedad | `ContratoTests.test_rechaza_solapamiento`, `test_acepta_dias_contiguos`, `test_propiedades_distintas_no_chocan` | CA-C05, CA-C06, CA-C07 | Completada |
| C-05 | Bloqueo de propiedad e inquilino dados de baja | `ContratoTests.test_propiedad_dada_de_baja`, `test_inquilino_dado_de_baja` | CA-C08, CA-C10 | Completada |
| C-06 | Baja de propiedad conserva historial | `PropiedadTests.test_baja_conserva_contratos` | CA-C09 | Completada |
| C-07 | Actualizar pruebas de cobranza al nuevo `Contrato` | Suite completa de `cobranza` en verde | Regresión | Completada |
| C-08 | Registro en el admin de Django | `AdminRegistroTests.test_modelos_registrados` | Uso local | Completada |

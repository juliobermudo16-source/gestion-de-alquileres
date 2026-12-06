# Tareas: documentos privados y comprobantes

| ID | Tarea | Prueba | Criterio | Estado |
|---|---|---|---|---|
| A-01 | Archivo en carpeta privada | `AlmacenamientoTests.test_fuera_de_carpeta_publica` | CA-A01 | Completada |
| A-02 | Tipo verificado por contenido | `ValidacionTests.test_acepta_tipos_permitidos`, `test_rechaza_tipo_disfrazado` | CA-A02 | Completada |
| A-03 | Tamaño máximo 5 MB | `ValidacionTests.test_rechaza_mayor_a_5mb` | CA-A03 | Completada |
| A-04 | Descarga del dueño con URL vigente | `DescargaTests.test_dueno_descarga` | CA-A04 | Completada |
| A-05 | URL vencida | `DescargaTests.test_url_vencida_404` | CA-A05 | Completada |
| A-06 | Otro inquilino recibe 404 | `DescargaTests.test_otro_inquilino_404` | CA-A06 | Completada |
| A-07 | Sin sesión redirige | `DescargaTests.test_sin_sesion_redirige` | CA-A07 | Completada |
| A-08 | Firma alterada | `DescargaTests.test_firma_alterada_404` | CA-A08 | Completada |
| A-09 | Staff descarga cualquiera | `DescargaTests.test_staff_descarga` | CA-A09 | Completada |
| A-10 | Comprobante obligatorio y vinculado al pago | `ComprobanteEnPortalTests.test_sin_comprobante_no_crea_pago`, `test_con_comprobante_vincula` | CA-A10 | Completada |
| A-11 | Enlace al comprobante en Mis pagos | `EnlaceComprobanteTests.test_pago_con_comprobante_tiene_enlace`, `test_pago_sin_comprobante_sin_enlace` | CA-A11 | Completada |

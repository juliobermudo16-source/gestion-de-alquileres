# Tareas: reclamos de mantenimiento

| ID | Tarea | Prueba | Criterio | Estado |
|---|---|---|---|---|
| R-01 | Descripción obligatoria | `ReclamoCreacionTests.test_rechaza_descripcion_vacia` | CA-R01 | Completada |
| R-02 | Contrato vigente en la fecha del reclamo | `ReclamoCreacionTests.test_rechaza_fuera_de_vigencia` | CA-R02 | Completada |
| R-03 | Alta en `nuevo` con historial | `ReclamoCreacionTests.test_nace_nuevo_con_historial` | CA-R03 | Completada |
| R-04 | Transiciones de un paso | `EstadosTests.test_avanza_un_paso`, `test_rechaza_salto` | CA-R04 | Completada |
| R-05 | Historial en cada cambio | `EstadosTests.test_cada_cambio_registra_historial` | CA-R05 | Completada |
| R-06 | Historial inmutable | `HistorialTests.test_no_se_modifica_ni_borra` | CA-R06 | Completada |
| R-07 | Propiedad tomada del contrato | `ReclamoCreacionTests.test_propiedad_del_contrato` | CA-R07 | Completada |
| R-08 | Responsable obligatorio | `EstadosTests.test_requiere_responsable` | CA-R08 | Completada |

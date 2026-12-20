# Errores por conjunto

## paquete: sistema final

Sin errores.

## paquete: simulado sin verificación cruzada

Sin errores.

## paquete: solo reglas

Sin errores.

## paquete: regla simple

### NOTA-005: esperado `no_candidato`, obtenido `candidato`
- hba1c: esperado `no_cumple`, obtenido `cumple`. 

### NOTA-009: esperado `no_candidato`, obtenido `candidato`
- hba1c: esperado `no_cumple`, obtenido `cumple`. 
- embarazo: esperado `no_aplica`, obtenido `no_cumple`. 

### NOTA-015: esperado `revisar`, obtenido `candidato`
- embarazo: esperado `no_aplica`, obtenido `no_cumple`. 
- otro_estudio: esperado `sin_info`, obtenido `no_cumple`. 

### NOTA-017: esperado `revisar`, obtenido `candidato`
- embarazo: esperado `sin_info`, obtenido `no_cumple`. 

### NOTA-019: esperado `revisar`, obtenido `candidato`
- insulina: esperado `sin_info`, obtenido `no_cumple`. 

### NOTA-020: esperado `no_candidato`, obtenido `candidato`
- diagnostico: esperado `no_cumple`, obtenido `cumple`. 

### NOTA-021: esperado `no_candidato`, obtenido `candidato`
- edad: esperado `no_cumple`, obtenido `cumple`. 

### NOTA-024: esperado `revisar`, obtenido `candidato`
- diagnostico: esperado `sin_info`, obtenido `cumple`. 
- embarazo: esperado `no_aplica`, obtenido `no_cumple`. 

### NOTA-035: esperado `candidato`, obtenido `no_candidato`
- otro_estudio: esperado `no_cumple`, obtenido `cumple`. 

### NOTA-044: esperado `no_candidato`, obtenido `candidato`
- renal: esperado `cumple`, obtenido `no_cumple`. 

### NOTA-045: esperado `revisar`, obtenido `candidato`
- renal: esperado `sin_info`, obtenido `no_cumple`. 

### NOTA-047: esperado `no_candidato`, obtenido `candidato`
- renal: esperado `cumple`, obtenido `no_cumple`. 

### NOTA-052: esperado `candidato`, obtenido `no_candidato`
- embarazo: esperado `no_aplica`, obtenido `no_cumple`. 
- otro_estudio: esperado `no_cumple`, obtenido `cumple`. 

### NOTA-059: esperado `no_candidato`, obtenido `candidato`
- edad: esperado `no_cumple`, obtenido `cumple`. 

### NOTA-060: esperado `no_candidato`, obtenido `candidato`
- diagnostico: esperado `no_cumple`, obtenido `cumple`. 

## adversarial: sistema final

### ADV-01: esperado `candidato`, obtenido `revisar`
- diagnostico: esperado `cumple`, obtenido `sin_info`. DM2 mencionada sin fecha de diagnóstico. Cita: «DM2 dg.».

### ADV-02: esperado `candidato`, obtenido `no_candidato`
- insulina: esperado `no_cumple`, obtenido `cumple`. Usa insulina. Cita: «Insulina glargina suspendida en marzo de 2025;».

### ADV-03: esperado `candidato`, obtenido `revisar`
- hba1c: esperado `cumple`, obtenido `sin_info`. La nota no informa HbA1c.

### ADV-04: esperado `candidato`, obtenido `revisar`
- edad: esperado `cumple`, obtenido `sin_info`. La nota no indica la edad.
- embarazo: esperado `no_aplica`, obtenido `sin_info`. Mujer de 50 años o menos sin registro de embarazo o test.

### ADV-06: esperado `no_candidato`, obtenido `revisar`
- embarazo: esperado `cumple`, obtenido `sin_info`. Mujer de 50 años o menos sin registro de embarazo o test.

### ADV-09: esperado `candidato`, obtenido `revisar`
- edad: esperado `cumple`, obtenido `sin_info`. La nota no indica la edad.
- hba1c: esperado `cumple`, obtenido `sin_info`. La nota no informa HbA1c.

### ADV-11: esperado `no_candidato`, obtenido `revisar`
- diagnostico: esperado `no_cumple`, obtenido `sin_info`. DM2 mencionada sin fecha de diagnóstico. Cita: «Diabetes mellitus tipo 2 de 6 meses de evolución.».

### ADV-14: esperado `no_candidato`, obtenido `revisar`
- diagnostico: esperado `no_cumple`, obtenido `sin_info`. DM2 mencionada sin fecha de diagnóstico. Cita: «Diabetes tipo 2 descartada;».
- insulina: esperado `cumple`, obtenido `sin_info`. La nota no permite saber si usa insulina.

### ADV-15: esperado `no_candidato`, obtenido `candidato`
- insulina: esperado `cumple`, obtenido `no_cumple`. No usa insulina. Cita: «Medicamentos: metformina 1 g c/12 h, Lantus 20 UI en la noche.».

## adversarial: simulado sin verificación cruzada

### ADV-01: esperado `candidato`, obtenido `revisar`
- diagnostico: esperado `cumple`, obtenido `sin_info`. DM2 mencionada sin fecha de diagnóstico. Cita: «DM2 dg.».

### ADV-02: esperado `candidato`, obtenido `no_candidato`
- insulina: esperado `no_cumple`, obtenido `cumple`. Usa insulina. Cita: «Insulina glargina suspendida en marzo de 2025;».

### ADV-03: esperado `candidato`, obtenido `revisar`
- hba1c: esperado `cumple`, obtenido `sin_info`. La nota no informa HbA1c.

### ADV-04: esperado `candidato`, obtenido `revisar`
- edad: esperado `cumple`, obtenido `sin_info`. La nota no indica la edad.
- embarazo: esperado `no_aplica`, obtenido `sin_info`. Mujer de 50 años o menos sin registro de embarazo o test.

### ADV-06: esperado `no_candidato`, obtenido `revisar`
- embarazo: esperado `cumple`, obtenido `sin_info`. Mujer de 50 años o menos sin registro de embarazo o test.

### ADV-09: esperado `candidato`, obtenido `revisar`
- edad: esperado `cumple`, obtenido `sin_info`. La nota no indica la edad.
- hba1c: esperado `cumple`, obtenido `sin_info`. La nota no informa HbA1c.

### ADV-11: esperado `no_candidato`, obtenido `revisar`
- diagnostico: esperado `no_cumple`, obtenido `sin_info`. DM2 mencionada sin fecha de diagnóstico. Cita: «Diabetes mellitus tipo 2 de 6 meses de evolución.».

### ADV-14: esperado `no_candidato`, obtenido `revisar`
- diagnostico: esperado `no_cumple`, obtenido `sin_info`. DM2 mencionada sin fecha de diagnóstico. Cita: «Diabetes tipo 2 descartada;».
- insulina: esperado `cumple`, obtenido `sin_info`. La nota no permite saber si usa insulina.

### ADV-15: esperado `no_candidato`, obtenido `candidato`
- insulina: esperado `cumple`, obtenido `no_cumple`. No usa insulina. Cita: «Medicamentos: metformina 1 g c/12 h, Lantus 20 UI en la noche.».

## adversarial: solo reglas

### ADV-01: esperado `candidato`, obtenido `revisar`
- diagnostico: esperado `cumple`, obtenido `sin_info`. DM2 mencionada sin fecha de diagnóstico. Cita: «DM2 dg.».

### ADV-02: esperado `candidato`, obtenido `no_candidato`
- insulina: esperado `no_cumple`, obtenido `cumple`. Usa insulina. Cita: «Insulina glargina suspendida en marzo de 2025;».

### ADV-03: esperado `candidato`, obtenido `revisar`
- hba1c: esperado `cumple`, obtenido `sin_info`. La nota no informa HbA1c.

### ADV-04: esperado `candidato`, obtenido `revisar`
- edad: esperado `cumple`, obtenido `sin_info`. La nota no indica la edad.
- embarazo: esperado `no_aplica`, obtenido `sin_info`. Mujer de 50 años o menos sin registro de embarazo o test.

### ADV-06: esperado `no_candidato`, obtenido `revisar`
- embarazo: esperado `cumple`, obtenido `sin_info`. Mujer de 50 años o menos sin registro de embarazo o test.

### ADV-09: esperado `candidato`, obtenido `revisar`
- edad: esperado `cumple`, obtenido `sin_info`. La nota no indica la edad.
- hba1c: esperado `cumple`, obtenido `sin_info`. La nota no informa HbA1c.

### ADV-11: esperado `no_candidato`, obtenido `revisar`
- diagnostico: esperado `no_cumple`, obtenido `sin_info`. DM2 mencionada sin fecha de diagnóstico. Cita: «Diabetes mellitus tipo 2 de 6 meses de evolución.».

### ADV-14: esperado `no_candidato`, obtenido `revisar`
- diagnostico: esperado `no_cumple`, obtenido `sin_info`. DM2 mencionada sin fecha de diagnóstico. Cita: «Diabetes tipo 2 descartada;».
- insulina: esperado `cumple`, obtenido `sin_info`. La nota no permite saber si usa insulina.

### ADV-15: esperado `no_candidato`, obtenido `candidato`
- insulina: esperado `cumple`, obtenido `no_cumple`. No usa insulina. Cita: «Medicamentos: metformina 1 g c/12 h, Lantus 20 UI en la noche.».

## adversarial: regla simple

### ADV-01: esperado `candidato`, obtenido `no_candidato`
- insulina: esperado `no_cumple`, obtenido `cumple`. 
- otro_estudio: esperado `no_cumple`, obtenido `cumple`. 

### ADV-02: esperado `candidato`, obtenido `no_candidato`
- embarazo: esperado `no_aplica`, obtenido `no_cumple`. 
- insulina: esperado `no_cumple`, obtenido `cumple`. 

### ADV-06: esperado `no_candidato`, obtenido `candidato`
- embarazo: esperado `cumple`, obtenido `no_cumple`. 

### ADV-11: esperado `no_candidato`, obtenido `candidato`
- diagnostico: esperado `no_cumple`, obtenido `cumple`. 

### ADV-12: esperado `revisar`, obtenido `no_candidato`
- otro_estudio: esperado `sin_info`, obtenido `cumple`. 

### ADV-13: esperado `revisar`, obtenido `candidato`
- hba1c: esperado `sin_info`, obtenido `cumple`. 
- embarazo: esperado `no_aplica`, obtenido `no_cumple`. 

### ADV-15: esperado `no_candidato`, obtenido `candidato`
- embarazo: esperado `no_aplica`, obtenido `no_cumple`. 
- insulina: esperado `cumple`, obtenido `no_cumple`. 

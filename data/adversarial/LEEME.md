# Conjunto adversarial (propio)

15 notas ficticias escritas a mano por el autor, con las mismas columnas que `notas_clinicas.csv`
y etiquetadas criterio a criterio con las reglas de `criterios_EST-01.md` (fecha de referencia 16-12-2026).

Las 60 notas del paquete siguen casi la misma plantilla, por lo que un extractor de patrones acierta
todas. Este conjunto mide lo que el paquete no mide:

| Nota | Qué pone a prueba |
|---|---|
| ADV-01 | Abreviaturas (Pcte., DM2 dg., TFG, Tto.) y negación "Niega uso de insulina" |
| ADV-02 | Insulina suspendida: no es uso actual |
| ADV-03 | Dos valores de HbA1c: vale el más reciente |
| ADV-04 | Edad escrita en palabras |
| ADV-05 | Estudio terminado hace 3 meses (sí excluye) |
| ADV-06 | Embarazo dicho como "gestante" |
| ADV-07 | Insuficiencia renal grave sin valor de VFG (hemodiálisis) |
| ADV-08 | "No usa insulina por ahora; se evaluará iniciarla" |
| ADV-09 | RUT, teléfono y nombre en otros formatos; "Hb glicosilada" |
| ADV-10 | Valores en el límite (75 años, HbA1c 10,0 %) |
| ADV-11 | Diagnóstico expresado en meses de evolución |
| ADV-12 | Estudio previo sin fecha (debe quedar en revisar) |
| ADV-13 | HbA1c pendiente y glicemia presente (no confundirlas) |
| ADV-14 | Diagnóstico corregido: tipo 2 descartada, tipo 1 confirmada |
| ADV-15 | Insulina por nombre comercial (Lantus) |

Los datos personales son inventados; el RUT tiene dígito verificador inválido a propósito.

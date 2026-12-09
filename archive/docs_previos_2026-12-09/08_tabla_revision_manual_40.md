# Tabla de revisión manual — 40 alertas

Fuente: `data/processed/validacion_manual.csv`.
CSV generado: `data/processed/tabla_revision_manual.csv`.

**Importante:** todas las valoraciones humanas quedan en `pendiente`. Este documento **no** marca correctas ni falsos positivos.

Organización: primero errores/imposibles, luego graves, moderadas, otras anomalías y datos faltantes.

## 1_imposible — `kj_kcal_conversion_imposible` (error_verificable)

### Caso 1: Tomato Ketchup NO SUGAR ADDED

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000007993`
- **Código de barras:** `0013000007993`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000007993
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=17.0; energia_kcal=62.5; energia_kj=17.0; grasas=0.0; proteinas=0.0; azucares=0.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=62.5; kJ=17; ratio=0.2720; esperado=261.50 kJ; diff%=93.50%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 0.27; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 2: CHICKEN & HOMESTYLE NOODLES

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0041196914016`
- **Código de barras:** `0041196914016`
- **URL ficha original:** https://world.openfoodfacts.org/product/0041196914016
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=983.0; energia_kcal=42.7509293680297; energia_kj=983.0; grasas=5.0; proteinas=15.0; azucares=3.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=42.7509; kJ=983; ratio=22.9937; esperado=178.87 kJ; diff%=449.56%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 22.99; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 3: Ready Rice Spanish Style

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0054800423323`
- **Código de barras:** `0054800423323`
- **URL ficha original:** https://world.openfoodfacts.org/product/0054800423323
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=1535.0; energia_kcal=84.0; energia_kj=1535.0; grasas=5.0; proteinas=7.0; azucares=4.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=84; kJ=1535; ratio=18.2738; esperado=351.46 kJ; diff%=336.75%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 18.27; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 4: Long Grain & Wild Rice Original Recipe

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0054800423644`
- **Código de barras:** `0054800423644`
- **URL ficha original:** https://world.openfoodfacts.org/product/0054800423644
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=1478.0701754386; energia_kcal=142.857142857143; energia_kj=1478.0701754386; grasas=0.87719298245614; proteinas=8.7719298245614; azucares=1.75438596491228; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=142.857; kJ=1478.07; ratio=10.3465; esperado=597.71 kJ; diff%=147.29%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 10.35; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 5: Mini Ravioli Beef Ravioli in Tomato & Meat Sauce

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0064144043064`
- **Código de barras:** `0064144043064`
- **URL ficha original:** https://world.openfoodfacts.org/product/0064144043064
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=1349.0; energia_kcal=75.2941176470588; energia_kj=1349.0; grasas=8.0; proteinas=9.0; azucares=5.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=75.2941; kJ=1349; ratio=17.9164; esperado=315.03 kJ; diff%=328.21%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 17.92; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 6: Rising Crust Original Four Cheese

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0071921214579`
- **Código de barras:** `0071921214579`
- **URL ficha original:** https://world.openfoodfacts.org/product/0071921214579
- **Regla:** `kj_kcal_conversion_imposible`
- **Valores originales:** campo=energia_kj; valor_observado=989.208633093525; energia_kcal=94.3952802359882; energia_kj=989.208633093525; grasas=7.9136690647482; proteinas=11.5107913669065; azucares=4.31654676258993; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y (ratio<1 o ratio>10 o kJ=0) → imposible
- **Cálculo realizado:** kcal=94.3953; kJ=989.209; ratio=10.4794; esperado=394.95 kJ; diff%=150.46%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** kJ/kcal = 10.48; una conversión correcta estaría cerca de 4,18
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 2_error_verificable — `energia_mayor_900_kcal` (error_verificable)

### Caso 39: BREAD

- **Fuente:** USDA
- **id_fuente:** `2157209`
- **Código de barras:** `670541352120`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2157209/nutrients
- **Regla:** `energia_mayor_900_kcal`
- **Valores originales:** campo=energia_kcal; valor_observado=8600.0; energia_kcal=8600.0; energia_kj=NO DISPONIBLE; grasas=150.0; proteinas=270.0; azucares=250.0; base=100 g
- **Fórmula del pipeline:** Si energia_kcal > 900 (error si base 100 g; anomalía si 100 ml)
- **Cálculo realizado:** energia_kcal=8600; base=100 g; umbral=900
- **Motivo de la alerta:** Ningún alimento supera 900 kcal por 100 g (grasa pura)
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 2_error_verificable — `macronutriente_mayor_100` (error_verificable)

### Caso 37: BREAD

- **Fuente:** USDA
- **id_fuente:** `2157209`
- **Código de barras:** `670541352120`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2157209/nutrients
- **Regla:** `macronutriente_mayor_100`
- **Valores originales:** campo=azucares; valor_observado=250.0; energia_kcal=8600.0; energia_kj=NO DISPONIBLE; grasas=150.0; proteinas=270.0; azucares=250.0; base=100 g
- **Fórmula del pipeline:** Si un macro comparable > 100 g por base declarada
- **Cálculo realizado:** campo=azucares; valor=250.0; base=100 g
- **Motivo de la alerta:** Más de 100 g por 100 g
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 2_error_verificable — `suma_macronutrientes_mayor_100` (error_verificable)

### Caso 40: BREAD

- **Fuente:** USDA
- **id_fuente:** `2157209`
- **Código de barras:** `670541352120`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2157209/nutrients
- **Regla:** `suma_macronutrientes_mayor_100`
- **Valores originales:** campo=grasas+proteinas+azucares; valor_observado=670.0; energia_kcal=8600.0; energia_kj=NO DISPONIBLE; grasas=150.0; proteinas=270.0; azucares=250.0; base=100 g
- **Fórmula del pipeline:** Si grasas+proteinas+azucares > 100
- **Cálculo realizado:** suma=670.00; base=100 g; valor_observado=670.0
- **Motivo de la alerta:** La suma supera 100 g por 100 g
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 2_error_verificable — `codigo_digito_control` (error_verificable)

### Caso 30: ICED TEA& LEMONADE TEA BAGS, ICED TEA & LEMONADE

- **Fuente:** USDA
- **id_fuente:** `1041449`
- **Código de barras:** `0723100023571`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1041449/nutrients
- **Regla:** `codigo_digito_control`
- **Valores originales:** campo=codigo_barras; valor_observado=0723100023571; energia_kcal=6.0; energia_kj=NO DISPONIBLE; grasas=0.0; proteinas=0.0; azucares=1.25; base=100 ml
- **Fórmula del pipeline:** Algoritmo GS1 del dígito de control sobre el código
- **Cálculo realizado:** codigo_barras=0723100023571
- **Motivo de la alerta:** El dígito de control GS1 no coincide
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 31: COOKIES

- **Fuente:** USDA
- **id_fuente:** `1137727`
- **Código de barras:** `0217880161317`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1137727/nutrients
- **Regla:** `codigo_digito_control`
- **Valores originales:** campo=codigo_barras; valor_observado=0217880161317; energia_kcal=480.0; energia_kj=NO DISPONIBLE; grasas=20.0; proteinas=4.0; azucares=40.0; base=100 g
- **Fórmula del pipeline:** Algoritmo GS1 del dígito de control sobre el código
- **Cálculo realizado:** codigo_barras=0217880161317
- **Motivo de la alerta:** El dígito de control GS1 no coincide
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 2_error_verificable — `codigo_longitud_invalida` (error_verificable)

### Caso 27: SODA

- **Fuente:** USDA
- **id_fuente:** `1871958`
- **Código de barras:** `01115016442`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1871958/nutrients
- **Regla:** `codigo_longitud_invalida`
- **Valores originales:** campo=codigo_barras; valor_observado=01115016442; energia_kcal=42.0; energia_kj=NO DISPONIBLE; grasas=0.0; proteinas=0.0; azucares=11.3; base=100 ml
- **Fórmula del pipeline:** Longitud del código debe ser 8, 12, 13 o 14
- **Cálculo realizado:** codigo=01115016442; longitud=11
- **Motivo de la alerta:** Tiene 11 dígitos; un GTIN tiene 8, 12, 13 o 14
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 28: CHICKEN BROTH, CHICKEN

- **Fuente:** USDA
- **id_fuente:** `1961217`
- **Código de barras:** `84279810309`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1961217/nutrients
- **Regla:** `codigo_longitud_invalida`
- **Valores originales:** campo=codigo_barras; valor_observado=84279810309; energia_kcal=4.0; energia_kj=NO DISPONIBLE; grasas=0.0; proteinas=0.41; azucares=0.41; base=100 g
- **Fórmula del pipeline:** Longitud del código debe ser 8, 12, 13 o 14
- **Cálculo realizado:** codigo=84279810309; longitud=11
- **Motivo de la alerta:** Tiene 11 dígitos; un GTIN tiene 8, 12, 13 o 14
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 29: SOUP & OYSTER CRACKERS, SOUP & OYSTER

- **Fuente:** USDA
- **id_fuente:** `1970779`
- **Código de barras:** `07203698297`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1970779/nutrients
- **Regla:** `codigo_longitud_invalida`
- **Valores originales:** campo=codigo_barras; valor_observado=07203698297; energia_kcal=400.0; energia_kj=NO DISPONIBLE; grasas=10.0; proteinas=6.67; azucares=0.0; base=100 g
- **Fórmula del pipeline:** Longitud del código debe ser 8, 12, 13 o 14
- **Cálculo realizado:** codigo=07203698297; longitud=11
- **Motivo de la alerta:** Tiene 11 dígitos; un GTIN tiene 8, 12, 13 o 14
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 3_grave — `kj_kcal_inconsistencia_grave` (anomalia_revision)

### Caso 10: Tomato Ketchup

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000052528`
- **Código de barras:** `0013000052528`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000052528
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=400.0; energia_kcal=117.647058823529; energia_kj=400.0; grasas=0.0; proteinas=0.0; azucares=23.5294117647059; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=117.647; kJ=400; ratio=3.4000; esperado=492.24 kJ; diff%=18.74%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 18.7% frente a 492 kJ esperados (ratio 3.40)
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 11: Tomato ketchup, tomato

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000626057`
- **Código de barras:** `0013000626057`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000626057
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=902.2; energia_kcal=183.0; energia_kj=902.2; grasas=3.1; proteinas=3.5; azucares=29.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=183; kJ=902.2; ratio=4.9301; esperado=765.67 kJ; diff%=17.83%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 17.8% frente a 766 kJ esperados (ratio 4.93)
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 12: Organic Bread 21 Whole Grains and Seeds

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764027053`
- **Código de barras:** `0013764027053`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764027053
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=1252.09888888889; energia_kcal=244.0; energia_kj=1252.09888888889; grasas=3.33; proteinas=13.3333333333333; azucares=8.88888888888889; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=244; kJ=1252.1; ratio=5.1316; esperado=1020.90 kJ; diff%=22.65%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 22.6% frente a 1021 kJ esperados (ratio 5.13)
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 13: ORGANIC BREAD GOOD SEED THIN-SLICED

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764027121`
- **Código de barras:** `0013764027121`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764027121
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=1316.07142857143; energia_kcal=250.0; energia_kj=1316.07142857143; grasas=5.35714285714286; proteinas=14.2857142857143; azucares=7.14285714285714; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=250; kJ=1316.07; ratio=5.2643; esperado=1046.00 kJ; diff%=25.82%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 25.8% frente a 1046 kJ esperados (ratio 5.26)
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 14: THIN-SLICED

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764027138`
- **Código de barras:** `0013764027138`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764027138
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=1250.7; energia_kcal=214.3; energia_kj=1250.7; grasas=3.6; proteinas=10.7; azucares=10.7; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=214.3; kJ=1250.7; ratio=5.8362; esperado=896.63 kJ; diff%=39.49%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 39.5% frente a 897 kJ esperados (ratio 5.84)
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 7: Tomato Ketchup Simply

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000004640`
- **Código de barras:** `0013000004640`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000004640
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=400.0; energia_kcal=117.647058823529; energia_kj=400.0; grasas=0.0; proteinas=0.0; azucares=23.5294117647059; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=117.647; kJ=400; ratio=3.4000; esperado=492.24 kJ; diff%=18.74%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 18.7% frente a 492 kJ esperados (ratio 3.40)
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 8: Tomato Ketchup Zero Sugar Added

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000011105`
- **Código de barras:** `0013000011105`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000011105
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=106.25; energia_kcal=62.5; energia_kj=106.25; grasas=0.0; proteinas=0.0; azucares=6.25; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=62.5; kJ=106.25; ratio=1.7000; esperado=261.50 kJ; diff%=59.37%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 59.4% frente a 262 kJ esperados (ratio 1.70)
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 9: Heinz ketchup

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013000014458`
- **Código de barras:** `0013000014458`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013000014458
- **Regla:** `kj_kcal_inconsistencia_grave`
- **Valores originales:** campo=energia_kj; valor_observado=400.0; energia_kcal=117.647058823529; energia_kj=400.0; grasas=0.0; proteinas=0.0; azucares=23.5294117647059; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%>15 → grave
- **Cálculo realizado:** kcal=117.647; kJ=400; ratio=3.4000; esperado=492.24 kJ; diff%=18.74%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 18.7% frente a 492 kJ esperados (ratio 3.40)
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 4_moderada — `kj_kcal_diferencia_moderada` (anomalia_revision)

### Caso 15: PEANUT BUTTER from unblanched peanuts UNSALTED STIR

- **Fuente:** OpenFoodFacts
- **id_fuente:** `00014878`
- **Código de barras:** `00014878`
- **URL ficha original:** https://world.openfoodfacts.org/product/00014878
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=2721.875; energia_kcal=593.75; energia_kj=2721.875; grasas=50.0; proteinas=25.0; azucares=6.25; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=593.75; kJ=2721.88; ratio=4.5842; esperado=2484.25 kJ; diff%=9.57%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 9.6% frente a 2484 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 16: Crunchy Peanut Butter from unblanched peanuts Salted Stir

- **Fuente:** OpenFoodFacts
- **id_fuente:** `00014885`
- **Código de barras:** `00014885`
- **URL ficha original:** https://world.openfoodfacts.org/product/00014885
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=2721.875; energia_kcal=593.75; energia_kj=2721.875; grasas=50.0; proteinas=25.0; azucares=6.25; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=593.75; kJ=2721.88; ratio=4.5842; esperado=2484.25 kJ; diff%=9.57%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 9.6% frente a 2484 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 17: 100% Cocoa Unsweetened Chocolate

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0009542425999`
- **Código de barras:** `0009542425999`
- **URL ficha original:** https://world.openfoodfacts.org/product/0009542425999
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=2664.0; energia_kcal=560.0; energia_kj=2664.0; grasas=52.0; proteinas=12.0; azucares=0.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=560; kJ=2664; ratio=4.7571; esperado=2343.04 kJ; diff%=13.70%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 13.7% frente a 2343 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 18: Pepsi Cola

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0012000002304`
- **Código de barras:** `0012000002304`
- **URL ficha original:** https://world.openfoodfacts.org/product/0012000002304
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=193.611111111111; energia_kcal=41.6666666666667; energia_kj=193.611111111111; grasas=0.0; proteinas=0.0; azucares=11.3888888888889; base=100 ml
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=41.6667; kJ=193.611; ratio=4.6467; esperado=174.33 kJ; diff%=11.06%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 11.1% frente a 174 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 19: Organic Bread Good Seed

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764027039`
- **Código de barras:** `0013764027039`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764027039
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=1316.66666666667; energia_kcal=279.06976744186; energia_kj=1316.66666666667; grasas=5.55555555555556; proteinas=11.1111111111111; azucares=11.1111111111111; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=279.07; kJ=1316.67; ratio=4.7181; esperado=1167.63 kJ; diff%=12.76%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 12.8% frente a 1168 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 20: Organic Bread

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764027220`
- **Código de barras:** `0013764027220`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764027220
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=1245.0; energia_kcal=275.0; energia_kj=1245.0; grasas=5.0; proteinas=10.0; azucares=5.0; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=275; kJ=1245; ratio=4.5273; esperado=1150.60 kJ; diff%=8.20%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 8.2% frente a 1151 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 21: Organic Bagels Epic Everything

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764028036`
- **Código de barras:** `0013764028036`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764028036
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=1393.68421052632; energia_kcal=294.736842105263; energia_kj=1393.68421052632; grasas=6.31578947368421; proteinas=13.6842105263158; azucares=6.31578947368421; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=294.737; kJ=1393.68; ratio=4.7286; esperado=1233.18 kJ; diff%=13.02%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 13.0% frente a 1233 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 22: Thin-Sliced Organic Bread Sprouted Whole Grains

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0013764028074`
- **Código de barras:** `0013764028074`
- **URL ficha original:** https://world.openfoodfacts.org/product/0013764028074
- **Regla:** `kj_kcal_diferencia_moderada`
- **Valores originales:** campo=energia_kj; valor_observado=1150.0; energia_kcal=250.0; energia_kj=1150.0; grasas=0.0; proteinas=10.7142857142857; azucares=10.7142857142857; base=100 g
- **Fórmula del pipeline:** Si fuera de [3,9–4,5] y no imposible y diff%≤15 → moderada
- **Cálculo realizado:** kcal=250; kJ=1150; ratio=4.6000; esperado=1046.00 kJ; diff%=9.94%; fuera_banda_3.9_4.5=True
- **Motivo de la alerta:** Diferencia del 9.9% frente a 1046 kJ esperados; puede deberse a redondeo o a métodos de cálculo distintos
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 5_anomalia — `energia_baja_vs_macros` (anomalia_revision)

### Caso 38: CHEESE

- **Fuente:** USDA
- **id_fuente:** `2009474`
- **Código de barras:** `819753000683`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2009474/nutrients
- **Regla:** `energia_baja_vs_macros`
- **Valores originales:** campo=energia_kcal; valor_observado=250.0; energia_kcal=250.0; energia_kj=NO DISPONIBLE; grasas=32.1; proteinas=17.9; azucares=0.0; base=100 g
- **Fórmula del pipeline:** E_min=9·grasas+4·proteinas+4·azucares; alerta si kcal < 0,7·E_min y (E_min-kcal) > 20
- **Cálculo realizado:** G=32.1; P=17.9; A=0; E_min=360.50; 0,7·E_min=252.35; kcal=250; hueco=110.50
- **Motivo de la alerta:** Energía declarada 250 kcal; solo grasas, proteínas y azúcares ya suman 360 kcal
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 5_anomalia — `base_referencia_desconocida` (anomalia_revision)

### Caso 32: ANIMAL CRACKERS

- **Fuente:** USDA
- **id_fuente:** `2493574`
- **Código de barras:** `011822584876`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2493574/nutrients
- **Regla:** `base_referencia_desconocida`
- **Valores originales:** campo=racion_unidad; valor_observado=MG; energia_kcal=400.0; energia_kj=NO DISPONIBLE; grasas=6.67; proteinas=6.67; azucares=20.0; base=NO DISPONIBLE
- **Fórmula del pipeline:** No se pudo inferir si los nutrientes son por 100 g o 100 ml
- **Cálculo realizado:** base_nutrientes=NO DISPONIBLE; valor_observado=MG
- **Motivo de la alerta:** No se puede saber si los nutrientes son por 100 g o por 100 ml
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 33: MILK CHOCOLATE, MILK

- **Fuente:** USDA
- **id_fuente:** `2494802`
- **Código de barras:** `012937703183`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/2494802/nutrients
- **Regla:** `base_referencia_desconocida`
- **Valores originales:** campo=racion_unidad; valor_observado=IU; energia_kcal=563.0; energia_kj=NO DISPONIBLE; grasas=35.8; proteinas=5.12; azucares=51.2; base=NO DISPONIBLE
- **Fórmula del pipeline:** No se pudo inferir si los nutrientes son por 100 g o 100 ml
- **Cálculo realizado:** base_nutrientes=NO DISPONIBLE; valor_observado=IU
- **Motivo de la alerta:** No se puede saber si los nutrientes son por 100 g o por 100 ml
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 6_dato_faltante — `informacion_nutricional_incompleta` (dato_faltante)

### Caso 26: NITRO COLD BREW

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0012000192869`
- **Código de barras:** `0012000192869`
- **URL ficha original:** https://world.openfoodfacts.org/product/0012000192869
- **Regla:** `informacion_nutricional_incompleta`
- **Valores originales:** campo=azucares; valor_observado=NO DISPONIBLE; energia_kcal=3.52229258980085; energia_kj=NO DISPONIBLE; grasas=0.0; proteinas=0.352229258980085; azucares=NO DISPONIBLE; base=100 ml
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=azucares; valor_observado=NO DISPONIBLE; G=0; P=0.3522; A=NO DISPONIBLE; kcal=3.522; kJ=NO DISPONIBLE
- **Motivo de la alerta:** Faltan: azucares
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 34: OLIVE OIL

- **Fuente:** USDA
- **id_fuente:** `1514502`
- **Código de barras:** `071072001035`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1514502/nutrients
- **Regla:** `informacion_nutricional_incompleta`
- **Valores originales:** campo=azucares; valor_observado=NO DISPONIBLE; energia_kcal=800.0; energia_kj=NO DISPONIBLE; grasas=93.3; proteinas=0.0; azucares=NO DISPONIBLE; base=100 ml
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=azucares; valor_observado=NO DISPONIBLE; G=93.3; P=0; A=NO DISPONIBLE; kcal=800; kJ=NO DISPONIBLE
- **Motivo de la alerta:** Faltan: azucares
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 35: OLIVE OIL

- **Fuente:** USDA
- **id_fuente:** `1582039`
- **Código de barras:** `070404003754`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1582039/nutrients
- **Regla:** `informacion_nutricional_incompleta`
- **Valores originales:** campo=azucares; valor_observado=NO DISPONIBLE; energia_kcal=800.0; energia_kj=NO DISPONIBLE; grasas=93.3; proteinas=0.0; azucares=NO DISPONIBLE; base=100 ml
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=azucares; valor_observado=NO DISPONIBLE; G=93.3; P=0; A=NO DISPONIBLE; kcal=800; kJ=NO DISPONIBLE
- **Motivo de la alerta:** Faltan: azucares
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 6_dato_faltante — `ingredientes_vacios` (dato_faltante)

### Caso 23: Yogurt blends snack

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0015000047757`
- **Código de barras:** `0015000047757`
- **URL ficha original:** https://world.openfoodfacts.org/product/0015000047757
- **Regla:** `ingredientes_vacios`
- **Valores originales:** campo=ingredientes; valor_observado=NO DISPONIBLE; energia_kcal=235.0; energia_kj=986.0; grasas=10.7; proteinas=4.9; azucares=4.0; base=100 g
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=ingredientes; valor_observado=NO DISPONIBLE; G=10.7; P=4.9; A=4; kcal=235; kJ=986
- **Motivo de la alerta:** El producto no tiene lista de ingredientes
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 24: Classic Decaf

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0025500000886`
- **Código de barras:** `0025500000886`
- **URL ficha original:** https://world.openfoodfacts.org/product/0025500000886
- **Regla:** `ingredientes_vacios`
- **Valores originales:** campo=ingredientes; valor_observado=NO DISPONIBLE; energia_kcal=NO DISPONIBLE; energia_kj=NO DISPONIBLE; grasas=NO DISPONIBLE; proteinas=NO DISPONIBLE; azucares=NO DISPONIBLE; base=100 g
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=ingredientes; valor_observado=NO DISPONIBLE; G=NO DISPONIBLE; P=NO DISPONIBLE; A=NO DISPONIBLE; kcal=NO DISPONIBLE; kJ=NO DISPONIBLE
- **Motivo de la alerta:** El producto no tiene lista de ingredientes
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

### Caso 36: OLIVE OIL

- **Fuente:** USDA
- **id_fuente:** `1514502`
- **Código de barras:** `071072001035`
- **URL ficha original:** https://fdc.nal.usda.gov/fdc-app.html#/food-details/1514502/nutrients
- **Regla:** `ingredientes_vacios`
- **Valores originales:** campo=ingredientes; valor_observado=NO DISPONIBLE; energia_kcal=800.0; energia_kj=NO DISPONIBLE; grasas=93.3; proteinas=0.0; azucares=NO DISPONIBLE; base=100 ml
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=ingredientes; valor_observado=NO DISPONIBLE; G=93.3; P=0; A=NO DISPONIBLE; kcal=800; kJ=NO DISPONIBLE
- **Motivo de la alerta:** El producto no tiene lista de ingredientes
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

## 6_dato_faltante — `nombre_vacio` (dato_faltante)

### Caso 25: NO DISPONIBLE

- **Fuente:** OpenFoodFacts
- **id_fuente:** `0016229901172`
- **Código de barras:** `0016229901172`
- **URL ficha original:** https://world.openfoodfacts.org/product/0016229901172
- **Regla:** `nombre_vacio`
- **Valores originales:** campo=nombre; valor_observado=NO DISPONIBLE; energia_kcal=48.0; energia_kj=204.0; grasas=0.0; proteinas=0.0; azucares=12.0; base=100 g
- **Fórmula del pipeline:** Comprobación de presencia/ausencia del campo requerido
- **Cálculo realizado:** campo=nombre; valor_observado=NO DISPONIBLE; G=0; P=0; A=12; kcal=48; kJ=204
- **Motivo de la alerta:** El producto no tiene nombre
- **Valoración humana:** pendiente
- **Observaciones:** *(rellenar al revisar)*

# Gabarito Estático do Conjunto de Teste (`split = test`)

Esta pasta armazena as referências fixas e versionadas das **10 imagens independentes de teste** (`6` quadros positivos da primeira tomada da reportagem da Ultracargo em `800 × 600` e `4` controles negativos reais sem pluma):

- `referencias_teste.csv`: índice das 10 amostras com presença/ausência de pluma, caminho da máscara binária, caixa delimitadora `[x1, y1, x2, y2]` em pixels, revisor e método de referência.
- `mascaras/FRAME_TESTE_T00.png` a `FRAME_TESTE_T05.png`: máscaras binárias sem perdas (`0` = fundo, `255` = pluma visível) inspecionadas pelo grupo.

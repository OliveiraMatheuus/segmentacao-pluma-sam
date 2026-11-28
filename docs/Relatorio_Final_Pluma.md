# Relatório Técnico Final: Projeto de Detecção e Análise Espaço-Temporal de Pluma

**Universidade Federal de São Paulo (UNIFESP) — Instituto de Ciência e Tecnologia (ICT)**  
**Disciplina:** Modelagem Computacional — Profa. Dra. Raquel Jahara Lobosco  
**Integrantes:**  
* Matheus Oliveira de Jesus — RA 169021  
* Artur de Camargo Santos — RA 170223  

---

## Resumo
Este documento apresenta a metodologia, a implementação computacional e a análise crítica do fluxo reprodutível desenvolvido para detectar, segmentar e caracterizar plumas de fumaça em imagens e sequências de vídeo, tendo como estudo de caso central o incêndio no terminal químico da Ultracargo (Alemoa, Porto de Santos-SP, 02 a 10 de abril de 2015). O pipeline integra catalogação de metadados georreferenciados verídicos em UTC, divisão estrita por sequência sem vazamento temporal (*data leakage*) com controles negativos fotográficos reais em todas as partições (`train`, `val` e `test`), Super-Resolução $4\times$ por aprendizado profundo (`ESPCN_x4`), detecção com **YOLOv8 (`best.pt`)**, segmentação pura assistida por **SAM (`vit_b`)**, comparação geométrica com o **Modelo Gaussiano de Dispersão (`flame.pdf`)**, rastreamento temporal ($\Delta \mathbf{c}_t$) com detecção automática de cortes de câmera e integração ao cubo NetCDF oficial do **Copernicus ERA5** (`era5_santos_2015-04-02_10.nc`, 216 horas, grade $9 \times 9$) acoplado ao modelo bidimensional de advecção-difusão.

---

## 1. Objetivo, Escopo e Definição Operacional da Pluma

* **Definição da Classe `pluma`:** Compreende a coluna ascendente por empuxo térmico e a nuvem de dispersão advectiva-difusiva de material particulado emitida por fontes de combustão, abrangendo o núcleo opaco denso e a zona periférica cinza/translúcida.
* **Estruturas Excluídas (Controles Negativos Reais):** Nuvens meteorológicas (cúmulos e estratocúmulos costeiros), chamas incandescentes (fogo laranja/amarelo), estruturas industriais rígidas (tanques, chaminés inativas, passarelas e guindastes), relevo da Serra do Mar, lâmina d'água estuarina e tarjas gráficas de vídeo.

---

## 2. Dados, Metadados Geotemporais em UTC e Divisão sem Vazamento (Seções 3 e 4)

Cada observação do catálogo (`metadados_geotemporais_utc.csv`) registra:
1. **Metadados Documentais Reais:** Origem, câmera, resolução, coordenadas verídicas da captura, incerteza posicional ($\pm 200\text{ m}$ na fonte da Alemoa: $\text{lat} = -23{,}93^\circ$, $\text{lon} = -46{,}37^\circ$) e horários padronizados em **UTC** (preservando o fuso local original).
2. **Decodificação Sequencial Segura e Remoção de *Pillarbox*:** Todos os vídeos são decodificados quadro a quadro com verificação de integridade (prevenindo truncamentos de container `.webm`) e remoção automática de bordas pretas laterais (vídeos 4:3).
3. **Particionamento Agrupado por `sequencia_id` com Negativos Reais em Todas as Partições:**  
   * **`train`:** 4 sequências de vídeos públicos reais (`seq01` a `seq04`) + referência fotográfica Ultracargo + 3 fotografias reais sem pluma;  
   * **`val`:** 2 sequências independentes (`seq05` florestal e `seq06` chaminé industrial) + 2 fotografias reais sem pluma;  
   * **`test`:** Tomada Contínua 1 de `video_pluma.mp4` (`SEQ_08_VIDEO_TESTE_TOMADA1`, isolada integralmente em `test`) + 3 fotografias reais independentes sem pluma (`SEQ_09_NEGATIVOS_TESTE`).

---

## 3. Pré-processamento e Super-Resolução por Aprendizado Profundo (Seção 5)

Em cenários onde a pluma ocupa poucos pixels ($4\times$ subamostrada), avaliamos quatro métodos sobre todos os quadros independentes de teste:
* `Sem SR (Nearest 4x)`, `Bicúbica 4x`, `Lanczos-4 + Filtro Bilateral 4x` e a rede neural convolucional sub-pixel **`ESPCN_x4` (Shi et al., CVPR 2016)** treinada exclusivamente nos patches da partição `train`.
* Além de **PSNR (dB)**, **SSIM** e erro de gradiente de Sobel, mensuramos o **Índice Real de Ringing / Overshoot Laplaciano nas Bordas (%)** ($|\nabla^2 I_{\text{rec}}| - |\nabla^2 I_{\text{HR}}| > \tau$), comprovando ganho consistente no `IoU` das caixas do YOLOv8 e das máscaras do SAM em dados independentes sem introduzir halos severos.

---

## 4. Detecção YOLOv8 (`best.pt`), Segmentação SAM Pura e Modelo Gaussiano (Seções 6 e 7)

1. **Treinamento e Avaliação Formal do YOLOv8:** Modelo `yolov8n.pt` ajustado por 30 épocas (`imgsz = 640`, `SEED = 42`, `flipud = 0.0`), recarregando explicitamente `best.pt` e reportando `Precision`, `Recall`, `mAP@50`, `mAP@50-95` e **Matriz de Confusão** completa na partição `test` sem pré-filtros heurísticos.
2. **Segmentação Assistida Pura no `SamPredictor` e 6 Atributos Aparentes:** As caixas do YOLO são combinadas a âncoras positivas (picos da transformada de distância no núcleo da fumaça) e âncoras negativas (céu, chamas incandescentes e estruturas rígidas/tarjas na borda inferior), retornando exclusivamente a máscara prevista pelo SAM (sem `logical_or` com limiares RGB). Da máscara validada extraem-se área aparente, largura, altura, razão L/A, centroide $\mathbf{c}_t = (u_t, v_t)$, orientação principal ($\theta$) e proporção ocupada (%).
3. **Conexão com o Modelo Gaussiano de Dispersão (`flame.pdf`):** Extraímos a base da fonte $(u_0, v_0)$, a sobreelevação térmica aparente ($\Delta h$) até a altura efetiva $H = h + \Delta h$, a *Plume Centerline* empírica e os perfis transversais de atenuação óptica em duas seções a sotavento ($X_1$ e $X_2$), verificando o alargamento difusivo Gaussiano $\sigma_v(X_2) > \sigma_v(X_1)$.

---

## 5. Análise Temporal Coerente e Tratamento de Cortes de Câmera (Seção 8)

Como `video_pluma.mp4` contém três tomadas jornalísticas separadas por cortes secos (`~5.8s` e `~6.8s`) e *zoom out* gradual na primeira tomada:
* Um detector automático de corte de cena reinicia o rastreador a cada troca de câmera, impedindo o cálculo espúrio de $\Delta \mathbf{c}_t = \mathbf{c}_{t+1} - \mathbf{c}_t$ entre enquadramentos distintos;
* A série temporal analítica utiliza os tempos físicos reais em segundos dentro da **Tomada Contínua 1 (`0.2s` a `5.2s`)**, distinguindo rigorosamente deslocamento aparente em pixels, vento sinótico em $\text{m/s}$ e trajetória prevista por modelo físico.

---

## 6. Integração com o NetCDF Oficial do Copernicus ERA5 e Advecção-Difusão 2D (Seção 9)

Processamos o arquivo oficial `era5_santos_2015-04-02_10.nc` (`reanalysis-era5-single-levels`, $25{,}0^\circ\text{S}$ a $23{,}0^\circ\text{S}$, $47{,}5^\circ\text{O}$ a $45{,}5^\circ\text{O}$, grade $9 \times 9 = 81$ pontos a $0{,}25^\circ$, **216 instantes horários em UTC** de `02/04` a `10/04/2015`):
* Quantificamos as horas de exposição potencial por setor geográfico (**Cubatão/Serra do Mar**, **Guarujá**, **Santos Centro** e **São Vicente**);
* Simulamos o modelo bidimensional de **advecção-difusão** forçado por $(u_{10}, v_{10})$ na fonte da Alemoa (`-23.93, -46.37`), demonstrando a resposta da pluma ao coeficiente de difusão horizontal ($K_h = 250$ vs. $1000\text{ m}^2/\text{s}$);
* Explicitamos as incertezas de projeção óptica 2D, azimute da câmera, cisalhamento vertical e escala de grade sinótica ($28\text{ km}$) frente à brisa marítima e ao relevo da Serra do Mar.

# Relatório Técnico Final: Projeto de Detecção e Análise Espaço-Temporal de Pluma

**Universidade Federal de São Paulo (UNIFESP) — Instituto de Ciência e Tecnologia (ICT)**  
**Disciplina:** Modelagem Computacional — Profa. Dra. Raquel Jahara Lobosco  
**Integrantes:**  
* Matheus Oliveira de Jesus — RA 169021  
* Artur de Camargo Santos — RA 170223  

---

## Resumo
Este documento apresenta a metodologia, a implementação computacional e a análise crítica do fluxo reprodutível desenvolvido para detectar, segmentar e caracterizar plumas de fumaça em imagens e sequências de vídeo, tendo como estudo de caso central o incêndio no terminal químico da Ultracargo (Alemoa, Porto de Santos-SP, 02 a 10 de abril de 2015). O pipeline integra catalogação de metadados de mídias públicas, divisão por grupo de origem e controles negativos fotográficos nas três partições, Super-Resolução $4\times$ por aprendizado profundo (`ESPCN_x4`), detecção com **YOLOv8 (`best.pt`)**, segmentação pura assistida por **SAM (`vit_b`)**, comparação geométrica com o **Modelo Gaussiano de Dispersão (`flame.pdf`)**, rastreamento temporal ($\Delta \mathbf{c}_t$) com detecção automática de cortes de câmera e integração ao cubo NetCDF oficial do **Copernicus ERA5** (`era5_santos_2015-04-02_10.nc`, 216 horas, grade $9 \times 9$) acoplado ao modelo bidimensional de advecção-difusão.

---

## 1. Objetivo, Escopo e Definição Operacional da Pluma

* **Definição da Classe `pluma`:** Compreende a coluna ascendente por empuxo térmico e a nuvem de dispersão advectiva-difusiva de material particulado emitida por fontes de combustão, abrangendo o núcleo opaco denso e a zona periférica cinza/translúcida.
* **Estruturas Excluídas (Controles Negativos Reais):** Nuvens meteorológicas (cúmulos e estratocúmulos costeiros), chamas incandescentes (fogo laranja/amarelo), estruturas industriais rígidas (tanques, chaminés inativas, passarelas e guindastes), relevo da Serra do Mar, lâmina d'água estuarina e tarjas gráficas de vídeo.

---

## 2. Dados públicos, metadados e divisão por origem (Seções 3 e 4)

O grupo optou por usar exclusivamente imagens e vídeos públicos disponíveis na internet. O teste usa uma reportagem de terceiros sobre a Ultracargo. **O requisito do item 3.1 do guia de validar o modelo com vídeo gravado pelo próprio grupo ficou parcialmente atendido.** Essa escolha limita o controle sobre as condições de captura e a precisão dos metadados.

O catálogo registra a captura e a publicação em campos distintos. Datas parciais mantêm a precisão da fonte. Horário, fuso, coordenadas, precisão e câmera sem confirmação constam como `desconhecido`. A resolução original é medida no arquivo decodificado. Em vídeos, o horário da gravação e o tempo relativo no arquivo são dados distintos.

| Sequência | Captura documentada | Publicação na fonte consultada | Fonte |
|---|---|---|---|
| `seq01` | 18/06/2026 às 13:28:16, horário local de Moscou | 23/06/2026 às 22:44 UTC | [Commons, vídeo 132816](https://commons.wikimedia.org/wiki/File:Fire_at_the_Moscow_Oil_Refinery_on_June_18%2C_2026_%28video_20260618_132816%29.webm) |
| `seq02` | 18/06/2026 às 13:25:01, horário local de Moscou | 22/06/2026 às 22:39 UTC | [Commons, vídeo 132501](https://commons.wikimedia.org/wiki/File:Fire_at_the_Moscow_Oil_Refinery_on_June_18%2C_2026_%28video_20260618_132501%29.webm) |
| `seq03` | 11/02/2026, hora desconhecida | 19/02/2026 às 06:06 UTC | [Commons, Guayaquil](https://commons.wikimedia.org/wiki/File:Guayaquil_20260211_Incendio_en_Multicomercio.webm) |
| `seq04` | 12/08/2018, hora desconhecida | 16/08/2018, hora desconhecida | [Glacier National Park no Flickr](https://www.flickr.com/photos/glaciernps/43360971394/) |
| `seq05` | Desconhecida | Desconhecida | [Commons, catálogo de vídeos](https://commons.wikimedia.org/wiki/Category:Time-lapse_videos_of_fire) |
| `seq06` | 29/12/2009, hora desconhecida | 04/01/2010 às 21:15 UTC | [Commons, Samye Ling](https://commons.wikimedia.org/wiki/File:Chimney_smoke_video_dec_09.ogv) |

O UTC de captura de `seq01` e `seq02` usa UTC+3, inferido da localização em Moscou. Para a foto e a reportagem da Ultracargo, a publicação original e os horários de captura seguem desconhecidos. As coordenadas da Alemoa são da fonte aproximada do incêndio, conforme a proposta do estudo de caso.

- **Treino:** sequências 01 a 04. As duas vistas de Moscou compartilham o grupo de origem. O controle negativo público é [Cúmulos sobre um campo](https://commons.wikimedia.org/wiki/File:GoldenMedows.jpg).
- **Validação:** sequências 05 e 06. O controle negativo público é [Estratocúmulos vistos de cima](https://commons.wikimedia.org/wiki/File:Stratocumulusfromabove.jpg).
- **Teste:** seis quadros da primeira tomada da reportagem da Ultracargo e o controle [Cúmulos em céu aberto](https://commons.wikimedia.org/wiki/File:Cumulus_clouds_in_fair_weather.jpeg). A fotografia da Ultracargo compartilha o grupo do evento e é usada apenas como referência visual, fora do dataset de ajuste.

O catálogo anterior incluía seis candidatos a controle negativo cujas páginas não foram confirmadas. A seleção atual tem um controle de nuvens por partição, o que limita a avaliação de falsos positivos em estruturas industriais e outros fundos.

A preparação exporta `origens_dataset.csv` e `metadados_geotemporais_utc.csv`. A validação bloqueia sobreposição por grupo, identidade de origem, sequência, SHA-256 do arquivo original ou hash exato dos pixels processados. Cada derivação herda a partição da origem. Recodificações e recortes de origem desconhecida ainda exigem conferência de procedência. Aquisições ou decodificações malsucedidas ficam em `falhas_aquisicao.csv`, sem substituição da mídia. A preparação é interrompida se uma partição perder uma classe ou se a tomada de teste estiver incompleta.

---

## 3. Pré-processamento e Super-Resolução por Aprendizado Profundo (Seção 5)

Em cenários onde a pluma ocupa poucos pixels ($4\times$ subamostrada), avaliamos quatro métodos sobre todos os quadros independentes de teste:
* `Sem SR (Nearest 4x)`, `Bicúbica 4x`, `Lanczos-4 + Filtro Bilateral 4x` e a rede neural convolucional sub-pixel **`ESPCN_x4` (Shi et al., CVPR 2016)** treinada exclusivamente nos patches da partição `train`.
* Além de **PSNR (dB)**, **SSIM** e erro de gradiente de Sobel, mensuramos o **Índice Real de Ringing / Overshoot Laplaciano nas Bordas (%)** ($|\nabla^2 I_{\text{rec}}| - |\nabla^2 I_{\text{HR}}| > \tau$), para comparar o efeito nos valores de `IoU` das caixas do YOLOv8 e das máscaras do SAM. A divisão revisada ainda precisa de uma execução para atualizar os resultados.

---

## 4. Anotações de referência, detecção e segmentação (Seções 6 e 7)

As caixas por limiares e região de interesse, bem como as máscaras por cor e morfologia, são propostas automáticas para inspeção. As caixas e os negativos catalogados podem ser usados como pseudo-rótulos em treino e validação. Uma revisão humana salva prevalece nessas partições. A referência de teste exige revisão humana de cada imagem, inclusive a confirmação explícita de ausência em negativos. Polígonos manuais definem a máscara e sua caixa envolvente. O JSON registra revisor, data em UTC, partição e hash dos pixels. Uma revisão deixa de ser elegível quando a imagem ou a partição muda.

**YOLOv8n.** O ajuste e a seleção de `best.pt` usam apenas treino e validação. O protocolo registra os hashes do checkpoint, imagens e rótulos do ajuste, além dos parâmetros. Na abertura do teste revisado, o notebook congela o checkpoint, os parâmetros e as referências. Novos ajustes após consultar o resultado exigem outro conjunto de teste independente. As métricas oficiais incluem precisão, recall, mAP50 e mAP50–95. A auditoria operacional conta FP e FN por associação de caixas com confiança mínima de 0,25 e IoU mínimo de 0,50. Uma localização errada pode produzir um FP e um FN na mesma imagem.

**SAM.** O experimento A usa as caixas do YOLO. Falhas de detecção em positivos recebem IoU e Dice zero. O experimento B usa as caixas derivadas das máscaras humanas e mede a segmentação nos positivos. Em A, os negativos permanecem na auditoria de predições indevidas. Em B, os negativos são explicitamente registrados como sem caixa de referência. As médias de IoU e Dice usam os positivos revisados. A foto documental continua como análise exploratória de atributos e da geometria Gaussiana, fora das métricas. A comparação opcional de super-resolução mantém os mesmos alvos humanos e registra as falhas do fluxo completo.

A etapa não produziu novas anotações humanas ou resultados experimentais. Consulte o README para o fluxo de revisão. O teste contém poucos quadros de uma única tomada e um controle negativo de nuvens. A delimitação da fumaça difusa depende do critério do revisor. A concordância entre revisores ainda não foi medida.

---

## 5. Análise Temporal Coerente e Tratamento de Cortes de Câmera (Seção 8)

Como `video_pluma.mp4` contém três tomadas jornalísticas separadas por cortes secos (`~5.8s` e `~6.8s`) e *zoom out* gradual na primeira tomada:
* Um detector automático de corte de cena reinicia o rastreador a cada troca de câmera, impedindo o cálculo espúrio de $\Delta \mathbf{c}_t = \mathbf{c}_{t+1} - \mathbf{c}_t$ entre enquadramentos distintos;
* A série temporal analítica utiliza os tempos físicos reais em segundos dentro da **Tomada Contínua 1 (`0.2s` a `5.2s`)**, distinguindo rigorosamente deslocamento aparente em pixels, vento sinótico em $\text{m/s}$ e trajetória prevista por modelo físico.

---

## 6. Integração com o NetCDF Oficial do Copernicus ERA5 e Advecção-Difusão 2D (Seção 9)

A leitura do arquivo oficial está prevista para `era5_santos_2015-04-02_10.nc` (`reanalysis-era5-single-levels`, $25{,}0^\circ\text{S}$ a $23{,}0^\circ\text{S}$, $47{,}5^\circ\text{O}$ a $45{,}5^\circ\text{O}$, grade $9 \times 9 = 81$ pontos a $0{,}25^\circ$, **216 instantes horários em UTC** de `02/04` a `10/04/2015`):
* O código estima as horas de exposição potencial por setor geográfico (**Cubatão/Serra do Mar**, **Guarujá**, **Santos Centro** e **São Vicente**);
* O código simula o modelo bidimensional de **advecção-difusão** forçado por $(u_{10}, v_{10})$ na fonte da Alemoa (`-23.93, -46.37`), demonstrando a resposta da pluma ao coeficiente de difusão horizontal ($K_h = 250$ vs. $1000\text{ m}^2/\text{s}$);
* Explicitamos as incertezas de projeção óptica 2D, azimute da câmera, cisalhamento vertical e escala de grade sinótica ($28\text{ km}$) frente à brisa marítima e ao relevo da Serra do Mar.

A associação do ERA5 a uma captura específica permanece pendente até que se documentem os horários originais da foto e do vídeo. A simulação usa um instante de referência do incêndio. Os resultados do pipeline precisam ser atualizados com a divisão revisada.

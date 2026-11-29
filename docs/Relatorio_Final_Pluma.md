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

O treino usa as sequências 01 a 04 e as duas vistas de Moscou compartilham o grupo de origem. A validação usa as sequências 05 e 06. O teste positivo usa seis quadros da primeira tomada da reportagem da Ultracargo. A fotografia documental do mesmo evento fica reservada à análise visual.

### Controles negativos com origem verificada

Cada partição tem quatro originais públicos e distintos, com uma foto por categoria. A tabela lista os arquivos que responderam com **HTTP 200** e foram decodificados no Brave. Os hashes SHA-256 obtidos dos bytes recebidos estão fixados no catálogo da célula 5. A seleção visual identifica cenas sem pluma visível. A confirmação do rótulo para o teste segue o fluxo de revisão humana.

| Partição | Categoria | Página de origem | Download testado | Dimensões decodificadas |
|---|---|---|---|---|
| `train` | Nuvens | [Cúmulos sobre um campo](https://commons.wikimedia.org/wiki/File:GoldenMedows.jpg) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/3/3c/GoldenMedows.jpg) | 1225 × 919 |
| `train` | Chaminé | [Chaminé industrial](https://commons.wikimedia.org/wiki/File:Factory_chimney.JPG) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/a/a5/Factory_chimney.JPG) | 933 × 1645 |
| `train` | Tanques | [Tanques de armazenamento](https://commons.wikimedia.org/wiki/File:Oil_Storage_Tanks_-_geograph.org.uk_-_1594936.jpg) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/8/84/Oil_Storage_Tanks_-_geograph.org.uk_-_1594936.jpg) | 640 × 430 |
| `train` | Porto | [Guindastes do terminal de Bremerhaven](https://commons.wikimedia.org/wiki/File:Port_cranes%2C_Container-Terminal_Bremerhaven.jpg) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/2/20/Port_cranes%2C_Container-Terminal_Bremerhaven.jpg) | 3696 × 2448 |
| `val` | Nuvens | [Estratocúmulos vistos de cima](https://commons.wikimedia.org/wiki/File:Stratocumulusfromabove.jpg) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/c/c1/Stratocumulusfromabove.jpg) | 1600 × 1200 |
| `val` | Chaminé | [Chaminé de antiga fábrica](https://commons.wikimedia.org/wiki/File:Former_factory_chimney_-_geograph.org.uk_-_4803688.jpg) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/c/c0/Former_factory_chimney_-_geograph.org.uk_-_4803688.jpg) | 1024 × 801 |
| `val` | Tanques | [Tanques de armazenamento em Belfast](https://commons.wikimedia.org/wiki/File:Oil_storage_tanks%2C_Belfast_%281%29_-_geograph.org.uk_-_874502.jpg) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/3/36/Oil_storage_tanks%2C_Belfast_%281%29_-_geograph.org.uk_-_874502.jpg) | 640 × 480 |
| `val` | Porto | [Terminal de contêineres de Hamburgo](https://commons.wikimedia.org/wiki/File:Container_Terminal_in_Hamburg_.jpg) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/a/a6/Container_Terminal_in_Hamburg_.jpg) | 4992 × 2808 |
| `test` | Nuvens | [Cúmulos em céu aberto](https://commons.wikimedia.org/wiki/File:Cumulus_clouds_in_fair_weather.jpeg) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/b/b5/Cumulus_clouds_in_fair_weather.jpeg) | 800 × 600 |
| `test` | Chaminé | [Chaminé de antiga fábrica de celulose em Tallinn](https://commons.wikimedia.org/wiki/File:Chimney_of_former_Pulp_factory_in_Tallinn_19_May_2012.JPG) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/6/6d/Chimney_of_former_Pulp_factory_in_Tallinn_19_May_2012.JPG) | 3216 × 4288 |
| `test` | Tanques | [Tanques de petróleo em Invergordon](https://commons.wikimedia.org/wiki/File:Oil-tanks_Invergordon-13_hg.jpg) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/d/d8/Oil-tanks_Invergordon-13_hg.jpg) | 6048 × 4024 |
| `test` | Porto | [Terminal de contêineres em Minneapolis](https://commons.wikimedia.org/wiki/File:Container_terminal_in_Minneapolis.jpg) | [JPEG original](https://upload.wikimedia.org/wikipedia/commons/0/0d/Container_terminal_in_Minneapolis.jpg) | 3947 × 2825 |

Os [12 JPEGs com atribuições e SHA-256](../data/raw/negativos/ATRIBUICOES.md) foram incluídos em `data/raw/negativos/`. A preparação procura a cópia local ou cache validado antes de consultar o GitHub Raw. O Commons é a última alternativa, com requisições sequenciais e espera conforme `Retry-After` em caso de HTTP 429. A preparação aceita a imagem somente após conferência do hash e decodificação. O OpenCV redimensiona a cópia de trabalho para 800 × 600. Falhas ficam em `falhas_aquisicao.csv`, e `distribuicao_negativos.csv` registra as imagens aceitas por partição e categoria.

A preparação exporta `origens_dataset.csv` e `metadados_geotemporais_utc.csv`. A validação bloqueia sobreposição por grupo, identidade de origem, sequência, SHA-256 do arquivo original ou hash exato dos pixels processados. Cada derivação herda a partição da origem. Recodificações e recortes de origem desconhecida ainda exigem conferência de procedência. Aquisições ou decodificações malsucedidas ficam em `falhas_aquisicao.csv`, sem substituição da mídia. A preparação é interrompida se uma partição perder uma classe ou se a tomada de teste estiver incompleta.

---

## 3. Comparação pareada de super-resolução 4× (Seção 5)

A comparação usa todas as imagens do teste revisado, incluindo os controles negativos. Em ambos os regimes, cada observação passa pelo original sem ampliação, Bicúbica, Lanczos-4 puro e ESPCN 4×. Os três métodos de ampliação recebem a mesma entrada. A Bicúbica usa `INTER_CUBIC` e Lanczos usa `INTER_LANCZOS4`. [Métodos de redimensionamento do OpenCV](https://opencv.org/blog/resizing-and-rescaling-images-with-opencv/)

- **Resolução disponível.** A imagem preparada para anotação é a entrada comum. Essa grade resulta da preparação do dataset. A origem das mídias e a ausência de pares independentes impedem afirmar desempenho em capturas naturalmente de baixa resolução comparadas com um original de maior resolução.
- **Degradação sintética.** A imagem preparada é reduzida por quatro em ambos os eixos com `INTER_AREA`. Ela é a referência alinhada das reconstruções 4×. PSNR compara os canais RGB e SSIM é calculado em cinza. A entrada reduzida sem ampliação permanece em outra grade e recebe campos vazios para essas métricas.

A arquitetura local da ESPCN usa convoluções 5/3/3, ativações Tanh e `PixelShuffle(4)` no canal de luminância. Os canais de crominância são interpolados por Bicúbica. A versão anterior do notebook inicializava a rede aleatoriamente e ajustava os pesos em `train`. O repositório não contém um checkpoint pré-treinado externo. A ficha local identifica versão da arquitetura, fator, semente, hashes das amostras de treino, versões de software e SHA-256 do checkpoint. A avaliação exige ficha compatível e carregamento estrito dos pesos. [Artigo da ESPCN](https://arxiv.org/abs/1609.05158)

Todas as variantes usam os mesmos checkpoints e limiares do YOLO e a mesma configuração de prompt do SAM. As caixas retornadas pelo Ultralytics estão na grade da variante fornecida ao modelo. A avaliação aplica fatores de escala por eixo para voltar à grade original. As máscaras binárias retornam por vizinho mais próximo. O protocolo não usa caixas revisadas para disparar o SAM quando o YOLO falha. A ausência numa imagem positiva conta como falso negativo caso não haja caixa associada e como zero na média de IoU e Dice de segmentação. [Formato de resultados do Ultralytics](https://docs.ultralytics.com/reference/engine/results)

O resumo reporta precisão e recall operacionais, AP de uma classe em 101 níveis de recall para IoU 0,50 e média de 0,50 a 0,95, IoU e Dice em positivos revisados, melhor IoU de caixa por imagem positiva e contagens de falsos positivos. O CSV por imagem guarda os tempos. O resumo usa medianas por estágio em milissegundos, após aquecimento numa imagem de validação. O tempo total mede ampliação, inferência e reprojeção. Ele exclui degradação sintética compartilhada, download, persistência, renderização e cálculo de métricas. O dispositivo e o hardware são registrados para interpretar as medições. O YOLO mantém seu redimensionamento interno em todos os métodos. O efeito medido corresponde ao fluxo completo.

O ganho deve ser avaliado por regime, considerando que o teste tem uma tomada positiva, quadros temporalmente correlacionados e quatro controles negativos catalogados de categorias distintas. Esta etapa implementa o protocolo. Os valores das tabelas e a figura dependem da execução com referências humanas e pesos registrados.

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

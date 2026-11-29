# Relatório técnico — Detecção e análise espaço-temporal de pluma

**UNIFESP, Modelagem Computacional · Profa. Dra. Raquel Jahara Lobosco**

Matheus Oliveira de Jesus (RA 169021) e Artur de Camargo Santos (RA 170223)

Este relatório documenta o protocolo do estudo de caso da Ultracargo, Santos/SP, de 2 a 10 de abril de 2015. A implementação foi revisada estaticamente. Os resultados numéricos, figuras e conclusões dependem da execução no Colab com referências humanas e dados oficiais.

## 1. Objetivo, escopo e perguntas

A classe pluma inclui fumaça visível da coluna e da região difusa. Nuvens, chamas, estruturas rígidas, reflexos, vegetação e tarjas ficam fora da classe. A área segmentada descreve a projeção de uma pluma na imagem.

| Pergunta | Avaliação e resultado esperado |
|---|---|
| PQ-01 · Detecção em diferentes condições e rejeição de confundidores | Precisão, recall, mAP50, mAP50–95, auditoria por imagem e FP/FN |
| PQ-02 · Consistência da forma segmentada, inclusive em contornos difusos | IoU e Dice de YOLO + SAM e de SAM com caixa humana |
| PQ-03 · Variação de forma, orientação e centroide | Série por trecho contínuo usando timestamps de apresentação |
| PQ-04 · Vento regional e compatibilidade com o transporte | ERA5 validado, correspondência somente com evidência e cenários relativos de dispersão |
| PQ-05 · Efeito da super-resolução sobre detecção, segmentação e fidelidade | Comparação pareada por regime, método e tempo; PSNR/SSIM quando há par alinhado |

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

## 3. Preparação, anotações e ajuste

O catálogo fixa os SHA-256 dos oito originais com pluma e dos 12 negativos. O notebook prioriza cópias locais, tenta GitHub Raw com a referência configurada e usa o Commons como alternativa com controle de HTTP 429. O original fica preservado. O redimensionamento para a grade de trabalho é aplicado à cópia preparada. A distribuição por classe, sequência, origem e partição e as falhas são exportadas. A preparação bloqueia repetição de origem ou conteúdo entre partições e ausência de classes.

Caixas heurísticas são propostas e podem ser pseudo-rótulos em treino e validação. Somente revisões com confirmação humana entram no teste. O painel do Colab apresenta imagem, proposta e correção. Salva polígonos desenhados, aprovação explícita da proposta ou confirmação de ausência, com revisor, UTC, hash dos pixels e partição. Máscaras aprovadas são armazenadas sem perdas. No teste, uma revisão de cada imagem é obrigatória. Sem revisão o ajuste e a avaliação final não prosseguem.

O ajuste de YOLOv8n usa somente treino e validação, com semente, épocas, resolução e aumentos registrados. O melhor checkpoint vem da validação. O protocolo confere dados, rótulos, configuração e hash para reutilização. A primeira abertura do teste vincula dados, referências, pesos e limiares, encerrando escolhas baseadas nessa coorte. Os resultados oficiais do Ultralytics e a contagem operacional de FP/FN são reportados separadamente. [Documentação do Ultralytics](https://docs.ultralytics.com/modes/val/)

## 4. SAM, descritores e super-resolução

No experimento A, o SAM ViT-B recebe a caixa do detector. Uma ausência do detector num positivo produz IoU e Dice zero. No B, a caixa é obtida da máscara humana e mede apenas a segmentação nos positivos. Falsos positivos são auditados. Nenhuma caixa humana é usada como fallback no fluxo A.

Área em px², largura e altura em px, razão adimensional, centroide em px, ângulo axial em graus e ocupação em porcentagem são medidas na grade da imagem. O eixo x aponta à direita e y para baixo. O ângulo é horário a partir de x, módulo 180°. Máscaras vazias têm área e ocupação zero. Outras medidas e ângulos de máscaras isotrópicas ficam ausentes. O ajuste gaussiano da foto documental serve como descrição exploratória de um perfil óptico em pixels. [Artigo do SAM](https://arxiv.org/abs/2304.02643)

A comparação SR inclui Original, Bicúbica, Lanczos-4 e ESPCN 4×. A resolução disponível e a degradação sintética são avaliadas separadamente. No sintético a entrada comum foi reduzida por área e as reconstruções 4× têm referência alinhada. PSNR em RGB e SSIM em cinza só são fornecidos nesse caso. A ESPCN local usa luminância, crominância interpolada e treino exclusivo em `train`. A ficha registra sua procedência e hash. No teste, checkpoints, coorte, regras e limiares são fixos. Caixas e máscaras voltam à grade humana. O CSV exporta erros, sobreposição e tempos. O custo mediano inclui ampliação, inferência e reprojeção. [Artigo da ESPCN](https://arxiv.org/abs/1609.05158)

## 5. Análise temporal

O ffprobe extrai os tempos de apresentação relativos e a decodificação é sequencial. A diferença dos centroides de quadros consecutivos fornece deslocamento em px; a divisão pelo intervalo real fornece velocidade aparente em px/s. O CSV mantém falhas, cortes, lacunas e mudanças visuais. A trilha e os gráficos reiniciam a cada descontinuidade. O vídeo processado mostra caixas, máscaras e trajetórias; é renderizado com FPS mediano. O intervalo do cálculo vem dos timestamps originais.

Mudanças de zoom, câmera e perspectiva podem alterar a posição e a forma aparentes. Os cortes automáticos são candidatos heurísticos e podem receber cortes adicionais conferidos pelo grupo. Sem calibração ou movimento de câmera estimado, essas medidas aparentes não fornecem velocidade física.

## 6. Vento ERA5 e dispersão física

A fonte aproximada está em -23,93° e -46,37°. O NetCDF deve ter u10 e v10 em m/s, 216 instantes UTC consecutivos de 02/04/2015 00Z a 10/04/2015 23Z e 81 pontos a 0,25°, de N/O/S/L -23,0 / -47,5 / -25,0 / -45,5. São validadas dimensões, unidades, cobertura e valores finitos. O código extrai nó próximo e interpolação bilinear. Quando há evidência do instante e local de captura, há interpolação temporal de u e v. Em falta de evidência, exporta-se o estado pendente. [Produto oficial ERA5](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=overview)

A magnitude é `hypot(u,v)`. O azimute de transporte é `atan2(u,v)` em graus normalizados, aumentando no sentido horário a partir do norte. A origem do vento difere em 180°. Direção é indefinida em calmaria. Campos vetoriais e séries são extraídos do NetCDF. Não há preenchimento espacial com séries pontuais. Em caso de download, o CDS é acessado por Secret e as saídas do cliente são suprimidas.

### Discretização e hipóteses

Para uma concentração areal relativa `C`, resolvemos `∂C/∂t + ∇·(V C) = K∇²C + S`. O vento `V` interpola o ERA5 no espaço e linearmente no tempo. Na última hora mantém-se o último campo. A malha 111×101 usa distâncias físicas por aproximação equiretangular local. O estado inicial é zero. A emissão contínua injeta uma unidade relativa por segundo na célula da fonte durante todo o intervalo. A condição de borda admite saída advectiva, concentração exterior zero no influxo e fluxo difusivo nulo.

Volumes finitos e Euler explícito usam advecção a montante de primeira ordem e difusão central. O limite conservador do passo combina taxas advectivas e difusivas nas duas direções e mantém CFL ≤ 0,85. A massa de cada hora é confrontada com a massa emitida menos a exportada, mais a correção de arredondamento. Valores negativos materiais, não finitos ou saldo divergente interrompem o cálculo.

K = 250 e 1.000 m²/s, emissão unitária, emissão contínua desde o início da janela e limiar de 1% do pico comum são **hipóteses experimentais**, não dados fornecidos pela professora. Os mapas e a animação comparam cenários na mesma escala. A análise geográfica reporta setores orientados em torno da fonte, áreas e limites lat/lon potencialmente alcançados. Esses setores não são polígonos de municípios. Não há medições independentes de concentração, taxa real de emissão, dinâmica vertical ou caracterização de exposição. A reanálise em 10 m e a grade de 0,25° suavizam brisa, relevo e circulação local.

## 7. Situação frente ao guia

| Item | Implementação | Pendência de evidência |
|---|---|---|
| 1 · Objetivo e escopo | Definição visual e estudo de caso | Conferir exemplos ambíguos na revisão |
| 2 · Perguntas | Cinco perguntas ligadas a experimentos e arquivos | Interpretar resultados do Colab |
| 3 · Dados e metadados | Originais, hashes, procedência e lacunas explícitas | Parcial no item 3.1, pela ausência deliberada de vídeo próprio; horários da Ultracargo sem confirmação |
| 4 · Divisão | Partições por origem, sequência e evento, com verificação de conteúdo e classes | Conferir o inventário efetivamente adquirido |
| 5 · Pré-processamento e SR | Transformações, quatro métodos, dois regimes e métricas condicionadas à referência | Executar com checkpoints e máscaras congelados |
| 6 · YOLO | Ajuste e validação isolados, protocolo e auditoria de erros | Executar com pesos compatíveis |
| 7 · SAM | Dois experimentos, descritores e máscaras humanas | Finalizar revisões e avaliar concordância |
| 8 · Temporal | PTS, cortes, lacunas, séries e vídeo | Conferir cortes, movimento da câmera e qualidade do vídeo |
| 9 · ERA5 | Validação do recorte, direções, mapas e simulação relativa | Fornecer NetCDF oficial; associação visual exige evidência |
| 10 · Reprodutibilidade | Configuração, Drive, manifestos, hashes e condições de reutilização | Gerar e guardar os artefatos de uma execução real |

O teste positivo cobre uma tomada e seus quadros são correlacionados. A amostra negativa melhora a diversidade de fundos, com cobertura limitada de condições de captura. As conclusões do trabalho devem refletir essas limitações.

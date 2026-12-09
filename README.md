# Detecção e análise espaço-temporal de pluma

**UNIFESP — Modelagem Computacional · Profa. Dra. Raquel Jahara Lobosco**  
**Autores:** Artur de Camargo Santos e Matheus Oliveira de Jesus

Projeto de Modelagem Computacional da UNIFESP para detecção, segmentação e análise espaço-temporal da pluma do incêndio da Ultracargo, em Santos/SP (`02` a `10` de abril de `2015`). O fluxo integra YOLOv8n, Segment Anything (SAM), super-resolução ESPCN 4×, análise temporal com consistência espaço-temporal, dados de vento do Copernicus ERA5 e um modelo bidimensional conservativo de advecção-difusão em volumes finitos.

## Vídeo de apresentação do projeto

- **Link direto (YouTube):** https://youtu.be/mstcaa6jr1g

[![Vídeo de apresentação do projeto no YouTube](https://img.youtube.com/vi/mstcaa6jr1g/hqdefault.jpg)](https://youtu.be/mstcaa6jr1g)

## Navegação do repositório

- [Vídeo de apresentação (YouTube)](https://youtu.be/mstcaa6jr1g)
- [Notebook principal](notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb)
- [Notebook histórico e exploratório](notebooks/Modelagem_Computacional.ipynb)
- [Relatório técnico](docs/Relatorio_Final_Pluma.md)
- [Guia de execução direta no Colab e local](docs/Execucao_Colab.md)
- [Catálogo de resultados](outputs/README.md)
- [Gabarito estático do conjunto de teste](data/anotacoes_teste/README.md)
- [Originais negativos e atribuições](data/raw/negativos/ATRIBUICOES.md)

## Síntese experimental

O pipeline extrai quadros padronizados (`800 × 600`) de sequências independentes agrupadas por origem (`train = 34`, `val = 16`, `test = 10`), treina a rede `ESPCNx4` (`train`) e o detector `YOLOv8n` (`train`/`val`), utiliza as caixas como prompts para o `SAM ViT-B` e extrai os seis descritores geométricos aparentes em pixels. Em seguida, acompanha os `274` quadros do vídeo com *timestamps* reais (`ffprobe`) e filtro de consistência espaço-temporal, integra a série horária ERA5 (`0,25°`, `10 m`) e simula cenários regionais de advecção-difusão (`K = 250` e `1.000 m²/s`).

| Avaliação | Resultado de referência observado |
|---|---|
| Detecção em dez imagens (`test`) | `5` TP, `31` FP, `1` FN (`Precision` operacional `0,139`, `Recall` `0,833`, `mAP50` `0,364`) |
| `YOLO + SAM` (Experimento A) | `IoU` `0,871` e `Dice` `0,928` nos seis positivos; máscara indevida nos quatro negativos |
| `SAM` com caixa de referência (Exp. B) | `IoU` `0,900` e `Dice` `0,947` nos positivos |
| Fotografia documental | `66.861 px` (`33,8%`) na ROI fixa vs. `139.853 px` (`70,7%`) na proposta multicaixa |
| Super-resolução (`test`) | `Original`, `Bicúbica`, `Lanczos` e `ESPCN` obtiveram `IoU` `0,871`, `0,836`, `0,837` e `0,835` (`~474 ms` vs. `~1.421–1.605 ms`) |
| Análise temporal | `274` quadros (`3` tomadas, cortes nos quadros `170` e `221`) com associação espaço-temporal por trecho contínuo |
| Meteorologia ERA5 e dispersão 2D | `216` horas UTC (`02–10/04/2015`), dois cenários de `K` e resíduo máximo de massa de `6,84 × 10⁻⁹` |

[Vídeo processado](outputs/videos/video_pluma_detectada_yolo_sam.mp4) · [Resultados e comparações visuais](outputs/README.md)

## Execução direta ("Run All" limpo)

O notebook principal é 100% linear e *stateless*, sem flags manuais de cache ou travas entre execuções:
1. Abra o notebook localmente ou no Google Colab (runtime com **GPU** recomendado) e clique em **Ambiente de execução → Executar tudo** (~3 minutos no Colab T4).
2. Todos os dados brutos (`data/raw/`), o gabarito de teste (`data/anotacoes_teste/`) e o NetCDF ERA5 (`data/Copernicus/`) são lidos diretamente do repositório (clonado automaticamente caso o notebook seja aberto avulso no Colab).
3. Todas as tabelas, figuras, vídeo, simulações, pesos treinados versionados (`outputs/pesos/espcn_x4_v1.pth` e `outputs/pesos/yolov8n_pluma_v1.pt`) e manifesto de reprodutibilidade são gravados diretamente nas subpastas oficiais de `outputs/`.

Consulte instruções detalhadas em [docs/Execucao_Colab.md](docs/Execucao_Colab.md).

## Mídias e requisitos acadêmicos

As atribuições e hashes SHA-256 das doze imagens negativas estão documentadas em `data/raw/negativos/ATRIBUICOES.md`. A gravação autoral prevista no item 3.1 do guia da disciplina permanece documentada como limitação explícita do estudo, que utiliza exclusivamente mídias públicas catalogadas.

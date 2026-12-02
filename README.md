# Detecção e análise espaço-temporal de pluma

Projeto de Modelagem Computacional da UNIFESP para detecção, segmentação e análise da pluma do incêndio da Ultracargo, em Santos/SP. O fluxo integra YOLOv8, Segment Anything (SAM), super-resolução ESPCN, análise temporal, ERA5 e um modelo bidimensional de advecção-difusão.

- [Notebook principal](notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb)
- [Notebook histórico e exploratório](notebooks/Modelagem_Computacional.ipynb)
- [Relatório técnico](docs/Relatorio_Final_Pluma.md)
- [Catálogo de resultados](outputs/README.md)
- [Originais negativos e atribuições](data/raw/negativos/ATRIBUICOES.md)

## Baseline experimental

O commit `6ce6b27` reúne a execução do Colab. O pipeline extrai quadros, separa eventos, ajusta YOLO com treino e validação, usa as caixas como prompts para SAM e calcula medidas aparentes no plano da imagem. ERA5 e a simulação em volumes finitos descrevem cenários regionais do período.

| Avaliação | Resultado observado |
|---|---|
| Detecção em dez imagens | 5 TP, 31 FP, 1 FN. Precisão operacional 0,139 e recall 0,833 |
| YOLO + SAM | IoU 0,871 e Dice 0,928 nos seis positivos. Máscara indevida nos quatro negativos |
| SAM com caixa da referência | IoU 0,900 e Dice 0,947 nos positivos, condicionados ao prompt assistido |
| Fotografia | 66.861 px na máscara original e 139.853 px na multicaixa. A coluna reaparece parcialmente e o porto entra na máscara |
| Super-resolução | Original, bicúbica, Lanczos e ESPCN alcançaram IoU 0,871, 0,836, 0,837 e 0,835. Tempos medianos de 474, 1.421, 1.605 e 1.480 ms |
| Temporal | 274 quadros, três tomadas e pico aparente de 9.101 px/s. Cortes nos quadros 170 e 221 |
| Meteorologia e dispersão | 216 horas UTC, dois cenários de K e resíduo máximo de massa de 6,84 × 10⁻⁹ unidades relativas |

Os seis positivos do teste vêm de uma tomada. Cinco contornos foram aprovados a partir de propostas e um foi desenhado. Todos os 34 exemplos de treino e 16 de validação estavam pendentes de revisão. A precisão operacional e a rejeição dos negativos limitam o uso autônomo. O vídeo inventariado e as evidências por imagem estão no catálogo. [Vídeo da baseline](outputs/videos/video_pluma_detectada_yolo_sam.mp4) · [Resultados e comparações visuais](outputs/README.md)

## Reprodução no Colab

O notebook principal preserva todos os resultados e figuras da baseline e pode ser executado de ponta a ponta com **Ambiente de execução → Executar tudo** (GPU recomendada). Na **1ª execução**, treina os modelos e gera todos os artefatos automaticamente; na **2ª execução**, reutiliza os pesos (`FORCAR_RETREINO = False`) e os resultados pesados já calculados (`REUTILIZAR_SAIDAS = True`) sem recalcular tudo do zero nem falhar por arquivos existentes. Consulte o passo a passo em [Guia de execução no Colab](docs/Execucao_Colab.md).

## Mídias e requisitos acadêmicos

O vídeo legado e sua prévia continuam em `data/outputs/`. A autorização de redistribuição da fotografia e da reportagem permanece desconhecida. Atribuições das doze imagens negativas estão documentadas. Conferir também as condições individuais dos vídeos de treino, frames derivados, sobreposições e saídas embutidas antes da publicação. A gravação própria prevista no item 3.1 continua pendente. O guia original da professora não consta do checkout.

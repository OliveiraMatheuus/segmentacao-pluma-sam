# Resultados experimentais

Esta pasta contém a baseline histórica do commit `6ce6b27`. Em pacotes posteriores, consulte o ID da sessão e o inventário para identificar os arquivos presentes. Arquivos ausentes são registrados em `manifestos/arquivos_ausentes.json`; a ausência não é substituída por valores ou resultados estimados.

## Estrutura

| Pasta | Conteúdo esperado |
|---|---|
| `figuras/` | Figuras gerais, comparações e gráficos não classificados nas pastas temáticas. |
| `segmentacoes/` | Máscaras, sobreposições, resultados YOLO/SAM e metadados da fotografia documental. |
| `videos/` | Vídeo `video_pluma_detectada_yolo_sam.mp4` e outras visualizações temporais em vídeo. |
| `metricas/` | CSVs de detecção e segmentação, auditorias e resumo das perguntas de pesquisa. |
| `analise_temporal/` | Séries de área, centroide, deslocamento, trajetória e velocidade aparente. |
| `super_resolucao/` | Comparações Original/Bicúbica/Lanczos/ESPCN, fidelidade e impacto em YOLO + SAM. |
| `era5/` | Campos de vento, associações observacionais condicionadas à evidência e gráficos meteorológicos. |
| `simulacao_dispersao/` | Mapas, animações, balanço de massa, cenários de difusividade e sensibilidade. |
| `manifestos/` | Reprodutibilidade, inventário, hashes, ausências, persistência e instruções de publicação. |
| `pesos/` | Pesos treinados versionados do experimento (`espcn_x4_v1.pth` e `yolov8n_pluma_v1.pt`). |

As subpastas são criadas pela célula final mesmo quando não há artefatos. O Git não preserva diretórios vazios; por isso este checkout contém apenas este README até a extração do ZIP.

## Segmentação da fotografia documental

A comparação [`segmentacoes/secao7a_comparacao_segmentacao_foto.png`](segmentacoes/secao7a_comparacao_segmentacao_foto.png), quando gerada, contém:

1. fotografia documental original;
2. método original, com SAM e ROI fixa ampla;
3. máscara proposta, com YOLO + SAM multicaixa;
4. sobreposição da nova máscara.

A proposta usa caixas YOLO, expansão controlada, subcaixas sobrepostas, múltiplos pontos automáticos positivos/negativos e fusão de máscaras. O método não usa pontos manuais. Se uma execução futura introduzir pontos escolhidos por uma pessoa, o artefato deve ser rotulado como **segmentação assistida**.

Não são reportados IoU, Dice ou outra métrica quantitativa para essa fotografia sem uma referência humana independente. A imagem original só é exportada individualmente se `EXPORTAR_ORIGINAL_FOTO=True` e a licença de redistribuição tiver sido confirmada.

## Métricas

- Detecção: precisão e recall operacionais, mAP@0,50, mAP@0,50:0,95, TP, FP, FN e TN na coorte revisada.
- Segmentação: IoU e Dice contra máscaras humanas revisadas, com falhas do detector explicitadas.
- Super-resolução: PSNR e SSIM apenas na degradação sintética com referência alinhada; impacto pareado sobre detecção, segmentação e tempo.
- Análise temporal: atributos em pixels e pixels por segundo. Sem calibração geométrica, não representam dimensões ou velocidades físicas.
- Dispersão: concentração e massa relativas. Os cenários não estimam concentração ambiental absoluta nem impacto à saúde.



## Índice visual após a exportação

- [comparação da fotografia documental](segmentacoes/secao7a_comparacao_segmentacao_foto.png)
- [SAM A/B e referência humana](segmentacoes/sam_a_b_referencia.png)
- [anotações e predições YOLO](segmentacoes/secao6_yolo_anotacoes_vs_predicoes.png)
- [comparação de super-resolução](super_resolucao/secao5_comparacao_super_resolucao.png)
- [série temporal da pluma](analise_temporal/serie_temporal_pluma.png)
- [campo de vento ERA5](era5/era5_vento.png)
- [comparação dos cenários de dispersão](simulacao_dispersao/dispersao_comparacao_K.png)
- [animação da dispersão](simulacao_dispersao/dispersao_temporal.gif)
- [vídeo processado](videos/video_pluma_detectada_yolo_sam.mp4)


## Leitura dos resultados

- Detecção operacional com confiança 0,25, NMS 0,45 e associação em IoU 0,50. Houve 31 FP e nenhum negativo corretamente rejeitado. [Métricas YOLO](metricas/metricas_detector_yolov8.csv)
- IoU e Dice médios descrevem os seis positivos. Os controles negativos têm um desfecho próprio. O experimento B recebe caixa de referência. [SAM por imagem](metricas/sam_teste_revisado_por_imagem.csv)
- A multicaixa cobre 70,71% da foto e inclui porções do terreno e do porto. A original cobre 33,81%. Falta referência independente para uma classificação quantitativa. [Comparação fotográfica](segmentacoes/secao7a_comparacao_segmentacao_foto.png)
- Em resolução disponível, a ampliação custa tempo e reduz a IoU média. Na degradação sintética, Lanczos obteve 37,23 dB e SSIM 0,919 e ESPCN obteve 28,68 dB e 0,824. [Resultados pareados](super_resolucao/impacto_sr_yolo_sam_test.csv)
- O pico de deslocamento do centroide ocorre dentro da primeira tomada. A série preserva os extremos. [Tabela temporal](analise_temporal/analise_temporal.csv)
- Foto e vídeo carecem de horário de captura confirmado. Os campos ERA5 descrevem o período regional. [Evidência temporal](era5/observacoes_era5.csv)
- O balanço fecha para K de 250 e 1.000 m²/s. Os mapas descrevem concentração relativa, com áreas de máximo temporal acima do limiar. [Balanço de massa](simulacao_dispersao/dispersao_balanco_massa.csv)
- Confira o hash do artefato antes de combinar tabelas, pesos ou figuras. O catálogo editorial é atualizado separadamente da execução. [Inventário histórico](manifestos/inventario_exportacao.csv) · [Execução no Colab](../docs/Execucao_Colab.md)

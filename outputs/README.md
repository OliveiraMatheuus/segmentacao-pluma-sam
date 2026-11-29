# Resultados experimentais

Esta pasta recebe a exportação organizada do notebook principal. Arquivos ausentes são registrados em `manifestos/arquivos_ausentes.json`; a ausência não é substituída por valores ou resultados estimados.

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

Nenhum valor de métrica é documentado aqui antes que o CSV correspondente exista.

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

Links de artefatos ausentes só passam a funcionar após o ZIP correspondente ser extraído; consulte o manifesto de ausências antes de interpretar um link quebrado.

## Artefatos já versionados

Enquanto a exportação final não é adicionada, há uma prévia e um vídeo processado em:

- [prévia GIF](../data/outputs/video_pluma_detectada_preview.gif)
- [vídeo YOLO + SAM](../data/outputs/video_pluma_detectada_yolo_sam.mp4)

O pipeline do vídeo é preservado: os ajustes específicos da fotografia não alteram a detecção quadro a quadro, a segmentação temporal, os centroides, as trajetórias, os deslocamentos ou as velocidades aparentes.

## Reprodução e exportação

1. Abra [`notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb`](../notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb) no Colab.
2. Use `USAR_DRIVE=True` para que pesos, anotações, protocolos e resultados apontem para `PROJETO_DRIVE`.
3. Em uma sessão que já contém os modelos carregados, execute somente `c14b_foto_refinamento_code` para atualizar a fotografia.
4. Execute `c24_export_code` para atualizar o manifesto científico, se os objetos da execução ainda estiverem na sessão.
5. Execute `c27_exportacao_github_code` isoladamente para organizar os arquivos existentes e baixar `resultados_projeto_pluma.zip`.

Em um runtime novo, execute as células de preparação e restauração até o carregamento de YOLO/SAM; os checkpoints válidos impedem novo treinamento. Não reexecute ERA5, vídeo ou a simulação apenas para gerar o ZIP.

## Persistência

Com `USAR_DRIVE=True`, o notebook lê e grava diretamente em `PROJETO_DRIVE`:

- `weights/**/best.pt` e `weights/yolo_protocolo_ajuste.json`;
- `weights/espcn_x4_pluma.pth` e `weights/espcn_x4_pluma.json`;
- `anotacoes_revisadas.json`;
- `protocolo_teste_yolo.json`;
- manifestos e configurações em `outputs/`.

YOLO, ESPCN e SAM mantêm verificações de hash, procedência e compatibilidade. Uma proposta automática nunca recebe status de revisão humana sem nome de revisor e ação explícita no painel.

## Publicação manual

Extraia o ZIP na raiz do repositório e revise licenças, ausências e alertas de tamanho. Depois:

```bash
git status --short
git add outputs README.md notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb
git diff --cached --stat
git commit -m "docs: publica resultados experimentais"
git push origin revisao/metodologia-pluma
```

Os comandos de commit e push são instruções para execução humana; o notebook não publica nem solicita credenciais do GitHub. Arquivos acima de 100 MiB não devem ser adicionados ao Git comum; considere Git LFS ou uma release após avaliação.

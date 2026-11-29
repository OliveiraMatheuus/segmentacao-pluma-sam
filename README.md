# Detecção e análise espaço-temporal de pluma

Projeto de Modelagem Computacional da UNIFESP para detecção, segmentação e análise da pluma do incêndio da Ultracargo, em Santos/SP. O fluxo integra YOLOv8, Segment Anything (SAM), super-resolução ESPCN, análise temporal, ERA5 e um modelo bidimensional de advecção-difusão.

- [Notebook principal](notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb)
- [Notebook exploratório](notebooks/Modelagem_Computacional.ipynb)
- [Relatório técnico](docs/Relatorio_Final_Pluma.md)
- [Catálogo de resultados](outputs/README.md)
- [Originais negativos e atribuições](data/raw/negativos/ATRIBUICOES.md)

## Visão geral dos resultados

O vídeo processado existente demonstra o pipeline temporal YOLO + SAM:

[![Prévia da detecção e segmentação](data/outputs/video_pluma_detectada_preview.gif)](data/outputs/video_pluma_detectada_yolo_sam.mp4)

O refinamento da fotografia documental preserva o método original e acrescenta uma alternativa automática com YOLO + SAM multicaixa. A exportação gera a fotografia, as duas segmentações, a nova sobreposição e uma comparação em quatro painéis. Nenhuma métrica é atribuída à fotografia sem referência humana independente.

Após a exportação do Colab, os resultados ficam organizados em `outputs/figuras`, `outputs/segmentacoes`, `outputs/videos`, `outputs/metricas`, `outputs/analise_temporal`, `outputs/super_resolucao`, `outputs/era5`, `outputs/simulacao_dispersao` e `outputs/manifestos`.

## Metodologia e métricas

- YOLO: ajuste apenas com treino/validação; seleção de `best.pt` pela validação; teste independente congelado.
- SAM: experimento A com caixa YOLO e experimento B com caixa derivada de máscara humana revisada.
- Detecção: precisão, recall, mAP@0,50, mAP@0,50:0,95 e auditoria TP/FP/FN/TN.
- Segmentação: IoU e Dice contra máscaras humanas independentes da predição.
- Super-resolução: comparação pareada entre Original, Bicúbica, Lanczos-4 e ESPCN 4×. PSNR/SSIM só são calculados quando existe referência sintética alinhada.
- Temporal: área, centroide, orientação, deslocamento e velocidade aparente em unidades da imagem.
- ERA5 e dispersão: vento oficial e cenários relativos de advecção-difusão com balanço de massa.

Os CSVs produzidos são a fonte dos valores quantitativos. A documentação não preenche resultados ainda ausentes.

## Google Colab

Abra o notebook pela referência `revisao/metodologia-pluma`, selecione GPU e configure a célula `c02_setup_code`.

| Opção | Uso |
|---|---|
| `USAR_DRIVE` | Use `True` para restaurar e persistir pesos, anotações, protocolos e saídas em `PROJETO_DRIVE`. |
| `PROJETO_DRIVE` | Padrão: `/content/drive/MyDrive/projeto_pluma_artefatos`. |
| `AUTORIZAR_AJUSTE_SEM_PESOS` | Mantenha `False` quando checkpoints válidos já existem. Só autoriza o primeiro ajuste antes de abrir o teste. |
| `EXECUTAR_COMPARACAO_SR` | Controla o experimento pareado de super-resolução. |
| `EXPORTAR_ORIGINAL_FOTO` | Padrão `False`; ative apenas com licença de redistribuição confirmada. |
| `SALVAR_ZIP_NO_DRIVE` | Salva uma cópia do ZIP final no Drive quando habilitado. |
| `CAMINHO_ERA5` | NetCDF ERA5 local ou caminho fornecido ao runtime. |
| `BAIXAR_ERA5_CDS` | Aquisição opcional via Secret; credenciais não pertencem ao notebook. |

### Retomada sem repetir treinamento

Com `USAR_DRIVE=True`, o notebook espera e valida:

- checkpoint YOLO `weights/**/best.pt` e protocolo `weights/yolo_protocolo_ajuste.json`;
- `weights/espcn_x4_pluma.pth` e sua ficha JSON;
- `anotacoes_revisadas.json` e `protocolo_teste_yolo.json`;
- checkpoint oficial do SAM, conferido por hash;
- manifestos e configurações já produzidos.

Pesos divergentes dos dados/configurações congelados são recusados. Anotações automáticas continuam propostas até uma pessoa informar o revisor e salvar ou aprovar explicitamente a revisão.

### Reexecução mínima

Se a sessão do Colab que executou os experimentos ainda está ativa:

1. execute `c14b_foto_refinamento_code` para gerar a nova comparação da fotografia;
2. execute `c24_export_code` para atualizar o manifesto reprodutível;
3. execute `c27_exportacao_github_code` para gerar e baixar o ZIP.

A célula `c27_exportacao_github_code` é autocontida e pode ser executada sozinha em outro runtime, desde que `/content/projeto_pluma_artefatos/outputs/` exista ou o Drive esteja montado. Ela não treina, não infere e não simula.

Em um runtime novo que também precise refazer a fotografia, execute as células de setup/aquisição e restauração até que `modelo_yolo`, `predictor`, `image_rgb` e as funções de segmentação estejam carregados. Os checkpoints do Drive evitam novos treinamentos. Não é necessário reprocessar vídeo, ERA5 ou dispersão apenas para exportar resultados existentes.

## Exportação dos resultados

A célula final:

- procura artefatos efetivamente existentes;
- elimina duplicatas por SHA-256 e ignora temporários/caches;
- organiza as categorias em `outputs/`;
- registra resultados esperados ausentes;
- inventaria tamanho e hash de cada arquivo;
- alerta para arquivos acima de 50 MiB e 100 MiB;
- registra checkpoints/anotações persistentes sem incluí-los no ZIP público;
- gera `/content/resultados_projeto_pluma.zip`;
- oferece download pelo Colab e cópia opcional no Drive.

## Publicação no GitHub

Extraia `resultados_projeto_pluma.zip` na raiz do checkout. Depois de revisar licenças, `outputs/manifestos/arquivos_ausentes.json` e os alertas de tamanho:

```bash
git status --short
git add outputs README.md notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb
git diff --cached --stat
git commit -m "docs: publica resultados experimentais"
git push origin revisao/metodologia-pluma
```

O notebook não faz commit, push ou autenticação. Arquivos acima do limite do Git comum devem ser publicados por Git LFS ou release somente após decisão humana.

## Limitações

- A mídia é pública e a licença da fotografia documental precisa ser confirmada antes da redistribuição individual.
- A fotografia é uma análise exploratória sem referência humana independente e sem métrica quantitativa.
- O teste positivo contém quadros correlacionados de uma única tomada; a generalização é limitada.
- Medidas visuais permanecem em pixels sem calibração geométrica.
- ERA5 e advecção-difusão são complementares e não convertem intensidade óptica em concentração absoluta nem estimam impacto ambiental/à saúde.

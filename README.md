# Detecção, Segmentação e Análise Espaço-Temporal de Plumas (YOLOv8 + SAM + Super-Resolução CNN + Copernicus ERA5)

**Universidade Federal de São Paulo (UNIFESP) — Modelagem Computacional**  
**Profa. Dra. Raquel Jahara Lobosco**  
**Integrantes:**  
* Matheus Oliveira de Jesus — RA 169021  
* Artur de Camargo Santos — RA 170223  

Este repositório implementa o fluxo computacional reprodutível fim a fim para detectar, segmentar e caracterizar plumas de fumaça em imagens e sequências de vídeo (estudo de caso central: incêndio no terminal químico da Ultracargo, Alemoa, Porto de Santos-SP, 02 a 10 de abril de 2015), integrando **YOLOv8 (`best.pt`)**, segmentação pura assistida por **SAM (`vit_b`)**, **Super-Resolução $4\times$ por Rede Neural Convolucional Sub-Pixel (`ESPCN_x4`)**, comparação com o **Modelo Gaussiano de Pluma (`flame.pdf`)**, rastreamento temporal ($\Delta \mathbf{c}_t$) com detecção automática de cortes de câmera e acoplamento ao cubo NetCDF oficial do **Copernicus ERA5** (`era5_santos_2015-04-02_10.nc`, 216 horas em UTC, grade $9 \times 9$) + modelo 2D de advecção-difusão.

---

## 📁 Estrutura do Repositório

```text
segmentacao-pluma-sam/
├── data/
│   ├── raw/                                    # Entradas originais preservadas
│   │   ├── Santos_Abril_2015_Ultracargo.png    # Fotografia documental aérea (Incêndio Ultracargo 2015)
│   │   ├── video_pluma.mp4                     # Vídeo de teste (Tomada 1 contínua isolada em test)
│   │   ├── negativos/                          # 12 JPEGs originais e atribuições
│   │   └── videos_treino/                      # 6 vídeos públicos reais de plumas (treino e validação)
│   └── outputs/                                # Vídeo renderizado pelo pipeline YOLOv8 + SAM
├── notebooks/
│   ├── Projeto_Final_Deteccao_Analise_Pluma.ipynb  # Notebook principal modular (v2.0 — Seções 1 a 10)
│   └── Modelagem_Computacional.ipynb           # Experimento exploratório inicial com SAM
├── docs/
│   └── Relatorio_Final_Pluma.md                # Relatório técnico consolidado
└── README.md                                   # Instruções de execução e reprodutibilidade
```

---

## 🚀 Como Executar (Google Colab — GPU T4 Recomendada)

1. Abra `notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb` no **Google Colab** e selecione `Ambiente de execução -> Alterar o tipo de ambiente de execução -> GPU T4`.
2. *(Opcional — Download direto via CDS API)*: Caso queira baixar o arquivo `era5_santos_2015-04-02_10.nc` diretamente do Copernicus Climate Data Store durante a execução, envie seu arquivo local `api copernicus.txt` para `/content/` no Colab (nunca versionado no Git, protegido por `.gitignore`). Caso não envie, o notebook utiliza automaticamente o NetCDF local/repositório ou o *fallback* da API histórica ERA5 (`216h UTC`).
3. Execute até a célula 7 e siga o fluxo de revisão abaixo. O ajuste do detector exige ativação explícita na célula 11.

## Dados públicos e validação

O grupo usa exclusivamente mídias públicas da internet. O teste positivo usa uma tomada de uma reportagem sobre a Ultracargo. A exigência do item 3.1 do guia de validar o modelo com vídeo gravado pelo próprio grupo ficou parcialmente atendida.

Para preparar e auditar os dados sem treinar, execute o notebook até a célula 7. Confira `metadados_geotemporais_utc.csv`, `origens_dataset.csv` e `falhas_aquisicao.csv` em `projeto_pluma_artefatos/outputs/`. O notebook interrompe a preparação se encontrar vazamento, se faltar alguma classe em uma partição ou se a tomada de teste estiver incompleta.

As partições são definidas pela origem do material. As duas vistas do incêndio de Moscou ficam no treino. A reportagem da Ultracargo fica no teste e a fotografia do mesmo evento é usada apenas como referência visual. Os controles negativos usam 12 originais do Commons, com quatro categorias por partição. A preparação confere o SHA-256 e a decodificação antes de aceitar a imagem e exporta `distribuicao_negativos.csv`. Falhas ficam em `falhas_aquisicao.csv`, com a URL tentada quando aplicável. A amostra inválida fica fora do dataset. O [relatório técnico](docs/Relatorio_Final_Pluma.md) detalha as datas, as fontes e as lacunas do catálogo.

### Imagens negativas no Colab

Os 12 JPEGs originais estão em [`data/raw/negativos/`](data/raw/negativos/ATRIBUICOES.md), com autoria, origem, licença adotada e SHA-256. Somam **32.489.647 bytes**. Ao preparar o dataset, o notebook procura primeiro os arquivos locais em um checkout, incluindo `/content/segmentacao-pluma-sam/`. O cache validado também é reaproveitado. Em seguida tenta o GitHub Raw da referência configurada em `PLUMA_GITHUB_REF` (padrão `main`). Defina a variável antes da célula 7 se os arquivos estiverem em outra branch ou commit.

O Commons entra como alternativa quando nenhuma cópia anterior é válida. As requisições a esse servidor são sequenciais, com intervalo mínimo de 2 s. Um HTTP 429 respeita `Retry-After` em segundos ou como data HTTP. Sem cabeçalho válido, os intervalos de nova tentativa são 5 s e 10 s. Após três tentativas ou quando a espera indicada excede 60 s, o notebook suspende o fallback do Commons pelo restante da execução. As falhas ficam em `falhas_aquisicao.csv`. A preparação continua exigindo positivos e negativos em cada partição.

Antes de as imagens estarem disponíveis na referência remota, o Colab pode usar um checkout ou uma cópia local da pasta no caminho acima. A [semântica de Retry-After](https://www.rfc-editor.org/rfc/rfc9110.html#section-10.2.3) orienta o tratamento do cabeçalho.

## Revisão manual e avaliação

1. Execute até a célula 7. Consulte a lista de IDs de teste e o arquivo `projeto_pluma_artefatos/outputs/auditoria_anotacoes.csv`. Revise todas as imagens do teste, inclusive as negativas, antes de consultar predições. As revisões de treino e validação são opcionais.
2. Em uma célula auxiliar, chame `visualizar_anotacao(image_id)` com o ID da imagem. Para ver a imagem sem a sugestão automática, use `visualizar_anotacao(image_id, mostrar_proposta=False)`. O eixo x cresce para a direita e o eixo y para baixo.
3. Trace o contorno da fumaça visível com polígonos simples. Cada polígono é uma lista de pelo menos três pares inteiros `(x, y)`. Para partes desconectadas, use polígonos separados. Inspecione o resultado com `visualizar_anotacao(image_id, poligonos)`. Depois de conferir, chame `salvar_revisao(image_id, "nome do revisor", poligonos)`. Passe `[]` somente após confirmar que a imagem não contém pluma.
4. Guarde o arquivo `projeto_pluma_artefatos/anotacoes_revisadas.json`. Em uma nova sessão, restaure-o no mesmo caminho. O notebook confere partição, identidade dos pixels e registro da revisão. Guarde também `protocolo_teste_yolo.json`, `weights/yolo_protocolo_ajuste.json` e o checkpoint indicado no protocolo para repetir uma avaliação após a abertura do teste.
5. Defina os parâmetros usando treino e validação. Quando for ajustar o detector, ative `TREINAR_YOLO` na célula 11. Para apenas recarregar o checkpoint registrado, deixe `False`. Execute as células 13 e 15 só após concluir a revisão. Para incluir super-resolução, prepare a célula 9 antes de abrir o teste, conforme a seção abaixo. Após a primeira abertura do teste, guarde o protocolo. Uma nova rodada de ajuste requer outro teste independente.

A célula 13 exporta `metricas_detector_yolov8.csv` e `deteccoes_yolo_teste_revisado.csv`. A célula 15 exporta `sam_teste_revisado_por_imagem.csv` e `sam_teste_revisado_resumo.csv`. Os resultados são produzidos apenas após revisão e execução dos modelos. Os testes leves do repositório podem ser executados com `python -m unittest discover -s tests`.

A lista de [originais verificados](docs/Relatorio_Final_Pluma.md#controles-negativos-com-origem-verificada) inclui os links diretos e dimensões decodificadas. Execute novamente até a célula 7 para atualizar a preparação. Os três novos controles de teste exigem revisão individual. Um protocolo de teste já aberto continua vinculado à sua coorte original. Os pesos e as fichas de ajuste existentes continuam vinculados aos inventários que os geraram.

## Comparação de super-resolução

- Prepare o dataset e revise todas as referências. Antes da célula 13, execute a célula 9 com `EXECUTAR_COMPARACAO_SR = True`. A ESPCN usa a implementação local 4×. Se os pesos ainda não existirem, habilite `TREINAR_ESPCN` para ajustá-la apenas em `train`. Para repetir a avaliação, deixe esse ajuste desabilitado e restaure `weights/espcn_x4_pluma.pth` e `weights/espcn_x4_pluma.json` sob `projeto_pluma_artefatos/`.
- Carregue o detector registrado na célula 11 e execute as células 13 e 15. O protocolo congelado inclui a configuração da comparação e os hashes dos checkpoints. Um teste já aberto sem esse protocolo requer outro conjunto independente para a comparação.
- Confira `super_resolucao_resumo.csv`, `impacto_sr_yolo_sam_test.csv`, `super_resolucao_caixas.json` e `figures/secao5_comparacao_super_resolucao.png` em `outputs/`. Os relatórios distinguem resolução disponível e degradação sintética. PSNR e SSIM aparecem apenas para reconstruções sintéticas alinhadas. Consulte o [relatório técnico](docs/Relatorio_Final_Pluma.md) para os critérios e as unidades.

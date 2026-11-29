# Detecção e análise espaço-temporal de pluma

Projeto de Modelagem Computacional da UNIFESP, com a Profa. Dra. Raquel Jahara Lobosco. O estudo de caso é o incêndio da Ultracargo em Santos/SP, de 2 a 10 de abril de 2015.

- [Notebook principal](notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb), roteiro de 26 células.
- [Notebook exploratório](notebooks/Modelagem_Computacional.ipynb), registro inicial de SAM.
- [Relatório técnico e confronto com o guia](docs/Relatorio_Final_Pluma.md).
- [Originais negativos e atribuições](data/raw/negativos/ATRIBUICOES.md). A pasta contém 12 JPEGs, 32.489.647 bytes.

## Google Colab

Abra o notebook principal usando a referência que contém **esta versão** e selecione aceleração GPU. Exporte ou preserve os artefatos no Google Drive para repetir a execução. O repositório usa mídias públicas, incluindo reportagem de terceiros. O item 3.1 do guia foi parcialmente atendido pela ausência de gravação própria.

### Configuração na célula 3

| Opção | Valor inicial e uso |
|---|---|
| `GITHUB_REF` / `PLUMA_GITHUB_REF` | `revisao/metodologia-pluma`. Aceita branch, tag ou SHA. Use SHA para fixar uma revisão publicada. |
| `USAR_DRIVE`, `PROJETO_DRIVE` | `False`. Ative e confirme a montagem para guardar revisões, pesos e saídas entre sessões. |
| `AUTORIZAR_AJUSTE_SEM_PESOS` | `False`. Use `True` para autorizar o primeiro ajuste, quando não houver um checkpoint registrado e o teste estiver fechado. |
| `EXECUTAR_COMPARACAO_SR` | `True`, para a execução experimental completa. Defina antes do primeiro teste. |
| `CAMINHO_ERA5` | Padrão: `data/Copernicus/b7a3b5934884864f4e5e5ca0eb8584ee.nc`. O notebook procura no checkout antes de tentar GitHub Raw na referência configurada. Se o arquivo ainda estiver só no workspace local, envie esse mesmo NetCDF para `/content/` ou indique seu caminho com `CAMINHO_ERA5`. |
| `BAIXAR_ERA5_CDS` | `False`. Para aquisição oficial, aceite a licença do produto no CDS, cadastre o Secret `CDSAPI_KEY` no Colab e ative a opção. |
| `CORTES_VIDEO_S` | Opcional, lista de tempos relativos com cortes identificados pelo grupo. |
| `OBSERVACOES_UTC_CONFIRMADAS` | Vazia. Somente com evidência, inclua as chaves `foto`/ `video` com `data_hora_utc` incluindo fuso, `latitude`, `longitude` e `evidencia`. |
| `DIFUSIVIDADES_M2S`, `FONTE_TAXA_REL`, `LIMIAR_RELATIVO_MAPA` | 250/1000 m²/s, taxa relativa unitária e limiar de 0,01 do pico comum. São hipóteses experimentais. |

### Ordem de execução

1. Execute **3 → 5 → 7**. Confira `falhas_aquisicao.csv`, `distribuicao_dataset.csv`, `distribuicao_origem_particao.csv` e `distribuicao_negativos.csv`.
2. Na saída da **7**, revise cada imagem de teste. Informe o revisor, selecione a imagem, clique para desenhar e feche cada polígono. Salve o desenho, aprove a proposta após inspeção ou confirme o negativo. O painel pode ser reaberto com `abrir_revisor_colab()`. Para treino ou validação, passe `"train"` ou `"val"`. Preserve `anotacoes_revisadas.json` no mesmo `BASE_DIR`. Se a seleção por timestamps mudar o hash, revise novamente as amostras indicadas na auditoria.
3. Execute **9 → 11 → 13 → 15 → 17 → 19 → 21 → 23 → 25**. Em caso de NetCDF ausente, forneça o arquivo e retome da **21**. O manifesto final fica em `outputs/experimento_reprodutibilidade_v3.json`, com `resumo_perguntas.csv` e os demais artefatos no mesmo diretório.
4. Preserve junto ao checkout os arquivos de revisão, o protocolo do teste, os checkpoints e fichas em `weights/`. Pesos incompatíveis são recusados. Se a coorte já foi aberta, retomar exige o mesmo protocolo; uma mudança de ajuste depois de consultar as métricas exige outro teste independente.

### Aquisição e recuperação

O notebook procura originais locais, inclusive em um checkout em `/content/segmentacao-pluma-sam/`, e cache validado. Depois consulta GitHub Raw na referência configurada. O Commons entra como alternativa. Para as fotos negativas, usa requisições em série com pelo menos 2 s entre tentativas, respeita `Retry-After` e suspende o fallback após três tentativas ou espera indicada acima de 60 s. O hash e a decodificação precedem a inclusão. Ambas as classes são obrigatórias em cada partição.

Se ainda estiver trabalhando com alterações locais, abra a cópia atualizada e disponibilize o checkout **da mesma revisão** ao runtime. O notebook aberto via GitHub só vê arquivos publicados na referência remota. O NetCDF espacial oficial é obrigatório para as células meteorológicas e físicas. Credenciais pertencem ao Secret ou ao ambiente. [Produto ERA5](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels?tab=overview)

# Execução e critérios de aceite no Colab

A baseline é a exportação do commit `6ce6b27`. Use a versão **editada** do notebook e disponibilize o checkout correspondente em `/content/segmentacao-pluma-sam`, inclusive `outputs/manifestos` e os dados. Os hashes do notebook no checkout e das entradas da sessão permitem investigar discrepâncias entre a cópia aberta e a cópia em disco. Use os dados de versão em `outputs/manifestos/experimento_reprodutibilidade_v3.json` para preparar o ambiente. O ajuste histórico registra Ultralytics 8.4.220. Uma versão diferente pode impedir o carregamento pelo protocolo de procedência.

## A. Retomada segura

Na célula `c02_setup_code`, mantenha:

```python
USAR_DRIVE = True
PROJETO_DRIVE = "/content/drive/MyDrive/projeto_pluma_artefatos"
REPOSITORIO = "/content/segmentacao-pluma-sam"
MODO = "RETOMAR_EXPERIMENTO"
EXPERIMENTO = "baseline-6ce6b27"
AUTORIZAR_NOVO_EXPERIMENTO = False
AUTORIZAR_AJUSTE_SEM_PESOS = False
HIPOTESE_NOVA_ESPCN = ""
EXECUTAR_COMPARACAO_SR = True
EXPORTAR_ORIGINAL_FOTO = False
REVISOR_CEGO = ""
```

1. Execute **c02** uma vez por sessão. Confira o diretório, os nove pares de hashes, as dez revisões e autorização desligada. Divergência exige recuperar o arquivo correspondente. O YOLO selecionado é identificado pelo protocolo do treinador. A pasta de resultados é `execucoes/<UUID>/outputs` dentro do experimento. Anote o UUID. Montagem e hashes ainda precisam de confirmação em runtime novo.
2. Execute **c02b_metricas**. Para analisar só dados arquivados, chame `comparar_sr_armazenada()`, execute **c23b_campos_armazenados** e chame `analisar_campos_armazenados()`. Execute **c27** para um ZIP parcial. Esse caminho dispensa todas as células de modelos, vídeo e simulação. Confira oito combinações regime–método, pares por imagem e 217 instantes por cenário no pós-processamento dos campos.
3. Para usar os pesos, siga **c04 → c06 → c06b_concordancia → c08 → c10 → c11b_modelos → c11c_sam → c11d_validacao → c11e_teste_inedito**. c08 e c10 carregam e verificam os modelos com o ajuste desativado. O aceite é obter os hashes da baseline e nenhuma época de treinamento. Não use “Executar tudo” para escolher uma tarefa parcial.
4. O painel de c06 abre a validação. Termine as 16 revisões antes de chamar `varrer_validacao()`. Confira resultados por imagem, categoria e configuração. A escolha maximiza a média de recall por caixa positiva e especificidade por imagem negativa, com desempate por precisão, confiança crescente e NMS crescente. O ranking usa somente validação. Registre o número pequeno de negativos. As caixas e os pares redundantes permanecem disponíveis para inspeção.
5. Para replicar as tabelas históricas e a fotografia, execute **c12 → c14 → c14b → c14c_ablacao**. Primeiro chame `validar_fusao()` sobre outras imagens revisadas. Examine caixas, pontos, máscara individual, adição de pixels e motivos de rejeição. Congele a regra antes de chamar `demonstrar_fusao()`. Os novos resultados ficam na sessão. O consenso pode perder fumaça tênue e pode manter fundo apoiado por prompts semelhantes.
6. Para perfis e vídeo, execute **c16 → c18**. Espere o CSV bruto, tabela de alertas por trecho, montagens 140–151 e um MP4 na pasta nova. Examine os alertas junto às imagens. A suavização fica dispensada e os extremos permanecem. Velocidade em px/s descreve o centroide aparente.
7. Para replicar **todo** o fluxo físico e compor o manifesto integral, execute **c20 → c22 → c24 → c27** depois das etapas anteriores. Para usar os NPZ existentes, pule c20, c22 e c24 e use c23b e c27. A área simultânea descreve uma hora e a acumulada descreve todos os instantes até aquela hora. Chegada indica a primeira célula acima do limiar a pelo menos a distância especificada, com resolução horária.
8. Extraia cada ZIP em um diretório novo identificado pelo UUID. Não o extraia por cima de `outputs/` do repositório. O inventário de 6ce6b27 inclui o hash do **catálogo editorial anterior**. A atualização intencional de `outputs/README.md` altera somente esse item documental.

### Revisões e conflitos

Em uma sessão exclusiva de revisão cega, configure `REVISOR_CEGO="r2"` em c02 antes de c06. A preparação suprime a exibição do mosaico e abre o painel sem proposta ou contorno de outro revisor. Apresente ao anotador apenas o painel, sem os outputs históricos embutidos. Para a revisão assistida, mantenha essa opção vazia.

Use `abrir_revisor_colab("train")`, `abrir_revisor_colab("val")` ou `abrir_revisor_colab("test")`. Use pseudônimos. Em retomada, o desenvolvimento usa um arquivo separado do JSON vinculado aos pesos. O teste histórico permanece congelado. Para modo cego, abra um painel em uma sessão destinada ao revisor com `abrir_revisor_colab("val", cego=True, segundo_revisor="r2")` e informe o mesmo pseudônimo no painel. Use pessoas que ainda não viram a proposta, em ordem cega antes da revisão assistida. Um segundo pseudônimo por si só não comprova independência. Para dois revisores cegos chame `concordancia_cega("r1","r2")`. A concordância é calculada na interseção das imagens revisadas, com ambos os vazios identificados separadamente.

Cada gravação compara o token do painel com o estado persistido, guarda a versão anterior por hash, substitui o JSON e relê o digest. Um conflito exige reabrir o painel. Em interrupção com pasta `.lock` remanescente, confirme que nenhuma sessão está gravando e preserve o JSON e o histórico antes da recuperação manual. Semântica de criação exclusiva, visibilidade entre montagens Drive e recuperação após desconexão precisam ser verificadas com duas sessões. Até essa verificação, use um escritor por arquivo.

### Métricas e predições armazenadas

A tabela operacional usa confiança 0,25, NMS 0,45 e associação em IoU 0,50. No cálculo de AP, a inferência parte de 0,001. A validação nativa do Ultralytics produz 0,364/0,087 e tem seu próprio pipeline de predição em lote, associação e integração. O cálculo pareado da SR usa caixas projetadas à grade de referência, pareamento por imagem em ordem de confiança, uma referência por positivo, duplicatas e caixas em negativos como FP. Ordena globalmente e tira a média do envelope em 101 níveis de recall para cada IoU de 0,50 a 0,95. O original desse protocolo deu 0,464/0,126. Use apenas esse avaliador para comparar os quatro métodos entre si. As caixas arquivadas permitem recalcular todos os métodos pelo mesmo caminho. O CSV operacional a 0,25 não contém todas as saídas internas da validação nativa a 0,001. Atribuir a diferença exatamente a predição, associação ou integração requer instrumentar e repetir a validação nativa com o checkpoint congelado.

## B. Novo experimento

1. Em c02 escolha `MODO="NOVO_EXPERIMENTO"`, `EXPERIMENTO="estudo-eventos-01"` (ID novo), `AUTORIZAR_NOVO_EXPERIMENTO=True`, `AUTORIZAR_AJUSTE_SEM_PESOS=False`, `EXECUTAR_COMPARACAO_SR=False` e `HIPOTESE_NOVA_ESPCN=""`. Mantenha os demais caminhos de A. O experimento passa a residir em `PROJETO_DRIVE/experimentos/<ID>`. O arquivo de preparação permite continuar nesse ID com a mesma versão de código. Nenhuma migração da baseline é necessária.
2. Execute **c02 → c02b → c04**. Para ampliar o desenvolvimento, forneça manualmente imagens locais e `expansao.json` na pasta do experimento. O JSON é uma lista com `split` (train ou val), `image_id`, `sequencia_id`, `origem_id`, `origem_grupo` (evento), `sha256_origem`, `arquivo_origem` (relativo), `fonte`, `licenca`, `data_captura`, `categoria` e `bbox_norm` (proposta YOLO normalizada xc,yc,w,h ou lista vazia para negativo). Para quadro derivado, registre a mídia original, licença e índice em `frame_origem`. Mantenha cada evento, origem e sequência em uma única partição. Confirme manualmente identidade de eventos publicados sob títulos distintos.
3. Priorize eventos novos, fumaça clara/escura, plumas parciais, várias escalas, vapor, nuvens, neblina, edifícios e instalações industriais. Registre condições e perspectiva nas fichas. Reserve eventos e controles inéditos para teste antes de escolher os parâmetros. Execute **c06 → c06b** e revise **todo** o treino e validação. Use o modo cego para a segunda referência. A preparação, a revisão e a avaliação dos pesos históricos em A precedem a decisão de retreinar.
4. **Somente depois da autorização do responsável**, na mesma sessão de preparação, defina `AUTORIZAR_AJUSTE_SEM_PESOS=True`, execute **c08 → c10**. Com SR desligada, a ESPCN não é ajustada. c10 exige inventário de treino/validação revisado, usa validação para selecionar o checkpoint e registra sua procedência. Guarde o conjunto de arquivos e o marcador. Em nova sessão de retomada desse ID, use `MODO="RETOMAR_EXPERIMENTO"`, ambas as autorizações desligadas e mantenha SR desligada. Disponibilize o SAM oficial íntegro na pasta de pesos. Para uma preparação interrompida antes da conclusão, volte ao modo novo do passo 1.
5. Execute **c11b → c11c → c11d → c11e**. Chame `varrer_validacao()`, congele a seleção e use `avaliar_teste_inedito(caminho_csv)`. Pule c12 e c14 de reprodução histórica. O CSV local exige `imagem,mascara,evento,sequencia,origem,sha_imagem,sha_mascara,revisor,modo`, com `modo=cego`. Caminhos são relativos ao CSV. Use referências binárias inclusive para negativos, fonte documentada e origens e eventos exclusivos. O catálogo deve incluir positivos e negativos. Use o mesmo catálogo primeiro com os pesos históricos, sem mudanças motivadas pelo resultado, e depois para a comparação previamente especificada. Registre exposições ao teste fora do notebook.
6. Confira TP/FP/FN por imagem e evento, IoU/Dice nos positivos incluindo falhas, rejeição de negativos e a condição com caixa de referência separadamente. A média macro usa eventos com métrica definida. Exporte com **c27**. Não use o teste para alterar a configuração e voltar a avaliá-la como inédita.

## Pendências de validação

Confirmar hashes e retomada dos modelos, versão das dependências, salvamento após aprovação, conflito entre duas abas e sessões, anexação de eventos novos, capacidade de rejeitar confundidores, comportamento da nova fusão e identidade dos timestamps do vídeo. Nenhuma dessas verificações foi executada durante a implementação estática. O modelo de volumes finitos, a fonte, os dois valores de K e o conjunto ERA5 permanecem os da baseline.

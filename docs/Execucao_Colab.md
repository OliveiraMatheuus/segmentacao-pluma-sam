# Execução Direta no Google Colab e Ambiente Local

O notebook principal ([Projeto_Final_Deteccao_Analise_Pluma.ipynb](../notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb)) possui fluxo **100% linear, determinístico e sem flags manuais de cache ou travas de estado**. Qualquer execução de **Executar tudo** (1ª, 2ª ou N-ésima vez) roda o pipeline completo do zero (~3 minutos em GPU T4) e atualiza limpa e diretamente todas as subpastas de `outputs/`.

## 1. Execução no Google Colab

1. Abra o notebook pelo badge **Open in Colab** no topo do arquivo (ou fazendo upload do `.ipynb`).
2. Selecione uma instância com **GPU** (**Ambiente de execução → Alterar o tipo de ambiente de execução → T4 GPU**).
3. Clique em **Ambiente de execução → Executar tudo**.
   - Se o repositório ainda não estiver em `/content/segmentacao-pluma-sam`, a célula de configuração executa `git clone --depth 1` automaticamente.
   - Os pesos base pré-treinados externos (`yolov8n.pt` e `sam_vit_b_01ec64.pth`) são baixados apenas uma vez para `weights_pretrained/`.
   - O notebook prepara os 60 quadros do dataset a partir de `data/`, carrega o gabarito fixo de `data/anotacoes_teste/`, treina `ESPCNx4` e `YOLOv8n`, avalia `YOLO + SAM` e super-resolução, processa os 274 quadros do vídeo, integra o NetCDF ERA5, executa a simulação 2D de advecção-difusão e gera `/content/resultados_projeto_pluma.zip` espelhando `outputs/`.

## 2. Execução Local

Com o repositório clonado localmente:

1. Abra `notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb` no Jupyter / VS Code e clique em **Run All**.
2. Todas as saídas e os pesos treinados versionados (`outputs/pesos/espcn_x4_v1.pth` e `outputs/pesos/yolov8n_pluma_v1.pt`) são gravados diretamente nas subpastas oficiais de `outputs/`.

## 3. Validação Automatizada (`pytest`)

Para validar rapidamente a integridade dos dados locais, do gabarito estático de teste, a ausência de vazamento entre partições e a sintaxe/limpeza estrutural do notebook (sem precisar de GPU ou rede):

```bash
python -m pytest -v
```

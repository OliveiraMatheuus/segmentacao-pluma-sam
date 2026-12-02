# Execução no Google Colab

O notebook principal ([Projeto_Final_Deteccao_Analise_Pluma.ipynb](../notebooks/Projeto_Final_Deteccao_Analise_Pluma.ipynb)) foi simplificado para funcionar diretamente com **Ambiente de execução → Executar tudo** tanto na **1ª execução** quanto na **2ª execução** (e seguintes), sem exigir clonagem manual, UUIDs por sessão ou remoção manual de travas.

## 1. Configuração rápida (Célula 3)

No topo da primeira célula de código, há apenas três chaves principais de controle:

```python
USAR_DRIVE = False        # False: salva na sessão local (./projeto_pluma_artefatos); True: persiste no Google Drive
FORCAR_RETREINO = False   # False: reutiliza pesos já treinados (ESPCN e YOLOv8) se existirem; True: treina novamente
REUTILIZAR_SAIDAS = True  # True: na 2ª execução reutiliza CSVs, vídeo e simulação 2D sem recalcular tudo do zero
```

## 2. Como funciona na 1ª e na 2ª execução

1. **1ª execução (ambiente limpo):**
   - Selecione um runtime com **GPU** no Colab e clique em **Ambiente de execução → Executar tudo**.
   - O notebook baixa/verifica automaticamente os dados públicos e os 12 negativos reais catalogados, inicializa as referências da partição de teste (`anotacoes_revisadas.json`) caso ainda não existam, treina os pesos `espcn_x4_pluma.pth` e `best.pt` (YOLOv8n), executa o benchmark com SAM, processa os 274 quadros do vídeo, integra o recorte ERA5, roda a simulação 2D de volumes finitos e gera o pacote `resultados_projeto_pluma.zip`.

2. **2ª execução seguida (mesma sessão ou Drive montado):**
   - Ao rodar novamente com `FORCAR_RETREINO = False` e `REUTILIZAR_SAIDAS = True`, o notebook detecta automaticamente os pesos e artefatos já calculados:
     - **ESPCN 4× e YOLOv8n:** carregam os checkpoints salvos sem retreinar;
     - **Benchmark de Super-Resolução, Vídeo completo (274 quadros) e Advecção-Difusão 2D:** carregam as tabelas, figuras, `.mp4` e `.npz` existentes sem refazer o processamento pesado e sem erros de diretório/arquivo já existente (`FileExistsError` / `RuntimeError`).

3. **Recalcular tudo do zero (opcional):**
   - Caso queira forçar um novo treinamento e recalcular todas as saídas na mesma pasta, basta definir `FORCAR_RETREINO = True` e `REUTILIZAR_SAIDAS = False` e clicar novamente em **Executar tudo** — os arquivos anteriores são sobrescritos de forma atômica e limpa.

## 3. Verificação automatizada local

Para executar a suíte de testes unitários (aquisição de negativos, protocolo de anotações, super-resolução e idempotência de 2ª execução) sem precisar de GPU ou rede:

```bash
python -m unittest discover -s tests -v
```

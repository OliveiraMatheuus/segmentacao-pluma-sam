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
│   │   ├── era5_santos_2015-04-02_10.nc        # NetCDF oficial Copernicus ERA5 (gerado/lido automaticamente)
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
3. Clique em **`Ambiente de execução -> Executar tudo`**. Todos os gráficos, CSVs, pesos (`best.pt`, `espcn_x4_pluma.pth`) e o manifesto `experimento_reprodutibilidade_v2.json` serão gerados em `./projeto_pluma_artefatos/`.

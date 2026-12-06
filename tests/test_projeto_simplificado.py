"""Testes leves de integridade dos dados locais, ausência de vazamento e sintaxe do notebook."""

import ast
import csv
import json
from pathlib import Path

import cv2
import numpy as np
import xarray as xr


REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
NOTEBOOK_PATH = REPO_ROOT / "notebooks" / "Projeto_Final_Deteccao_Analise_Pluma.ipynb"


def test_existencia_dados_locais_e_era5():
    """Garante que todas as mídias brutas, negativos, gabarito de teste e ERA5 existem localmente."""
    assert (DATA_DIR / "raw" / "Santos_Abril_2015_Ultracargo.png").is_file()
    assert (DATA_DIR / "raw" / "video_pluma.mp4").is_file()

    videos_treino = list((DATA_DIR / "raw" / "videos_treino").glob("*.*"))
    assert len(videos_treino) == 6, f"Esperados 6 vídeos de treino/val, encontrados {len(videos_treino)}"

    negativos = [
        p for p in (DATA_DIR / "raw" / "negativos").iterdir()
        if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}
    ]
    assert len(negativos) == 12, f"Esperadas 12 fotos negativas, encontradas {len(negativos)}"
    assert (DATA_DIR / "raw" / "negativos" / "ATRIBUICOES.md").is_file()

    era5_nc = DATA_DIR / "Copernicus" / "b7a3b5934884864f4e5e5ca0eb8584ee.nc"
    assert era5_nc.is_file()
    with xr.open_dataset(era5_nc) as ds:
        assert "u10" in ds.variables and "v10" in ds.variables
        dim_t = "valid_time" if "valid_time" in ds.dims else "time"
        assert ds.sizes[dim_t] == 216


def test_gabarito_estatico_teste_integro():
    """Valida as 10 referências estáticas do conjunto de teste (6 positivas + 4 negativas)."""
    pasta_gab = DATA_DIR / "anotacoes_teste"
    csv_ref = pasta_gab / "referencias_teste.csv"
    assert csv_ref.is_file()

    with csv_ref.open("r", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))

    assert len(linhas) == 10
    positivos = [r for r in linhas if int(r["contem_pluma"]) == 1]
    negativos = [r for r in linhas if int(r["contem_pluma"]) == 0]
    assert len(positivos) == 6
    assert len(negativos) == 4

    for row in positivos:
        mask_path = pasta_gab / row["arquivo_mascara"]
        assert mask_path.is_file(), f"Máscara ausente: {mask_path}"
        mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        assert mask is not None and mask.shape == (600, 800)
        assert int(np.sum(mask > 127)) > 1000
        bbox = json.loads(row["bbox_xyxy"])
        assert len(bbox) == 4 and bbox[2] > bbox[0] and bbox[3] > bbox[1]


def test_ausencia_vazamento_entre_particoes():
    """Verifica que nenhum evento/grupo ou arquivo compartilha mais de uma partição (train/val/test)."""
    nb = json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))
    ns = {"DATA_DIR": DATA_DIR, "FONTE_ULTRACARGO": {"latitude": -23.93, "longitude": -46.37, "incerteza_loc_m": "~1000 m"}}

    celula_cat = next(c for c in nb["cells"] if c.get("id") == "c04_catalogo_extracao")
    arvore = ast.parse("".join(celula_cat["source"]))
    apenas_dados = [no for no in arvore.body if not isinstance(no, ast.FunctionDef)]
    exec(compile(ast.Module(body=apenas_dados, type_ignores=[]), "catalogo", "exec"), ns)

    origens = [
        ns["FOTO_ULTRACARGO"],
        ns["VIDEO_ULTRACARGO"],
        *ns["CATALOGO_VIDEOS_TREINO_VAL"],
        *ns["CATALOGO_NEGATIVOS_REAIS"],
    ]

    for chave in ("origem_id", "origem_grupo", "arquivo"):
        particao_por_valor = {}
        for item in origens:
            val = item[chave]
            sp = item["split"]
            assert sp in {"train", "val", "test"}
            anterior = particao_por_valor.setdefault(val, sp)
            assert anterior == sp, f"Vazamento detectado em {chave}={val}: {anterior} vs {sp}"

    # As duas vistas do mesmo evento de Moscou devem permanecer juntas em train
    grupos_moscou = {
        v["split"] for v in ns["CATALOGO_VIDEOS_TREINO_VAL"]
        if v["origem_grupo"] == "MOSCOU_REFINARIA_2026-06-18"
    }
    assert grupos_moscou == {"train"}

    # Cada partição deve possuir as 4 categorias de controles negativos
    for sp in ("train", "val", "test"):
        cats = {n["categoria_negativo"] for n in ns["CATALOGO_NEGATIVOS_REAIS"] if n["split"] == sp}
        assert cats == {"nuvens", "chamine", "tanques", "porto"}


def test_sintaxe_e_ausencia_de_overengineering_no_notebook():
    """Garante que todas as células compilam e que travas/caches antigos foram removidos."""
    nb = json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))
    assert nb["nbformat"] == 4

    celulas_codigo = [c for c in nb["cells"] if c.get("cell_type") == "code"]
    assert len(celulas_codigo) >= 10

    tokens_banidos = (
        "USAR_DRIVE",
        "FORCAR_RETREINO",
        "REUTILIZAR_SAIDAS",
        "CONGELAMENTO_YOLO",
        "PROTOCOLO_TESTE",
        "FICHA_ESPCN",
        "usar_cache",
        "arquivos_disp_cache",
        "url_github_raw",
        "baixar_arquivo_seguro",
        "cdsapi",
        "getsource",
        "calcular_map_sr",
        "mask_sam_rev",
        "anotacoes_revisadas.json",
        "garantir_revisoes_padrao_teste",
    )

    codigo_completo = []
    for idx, celula in enumerate(celulas_codigo):
        src = "".join(celula["source"])
        ast.parse(src, filename=f"cell_{idx}")
        compile(src, f"cell_{idx}", "exec")
        assert celula.get("outputs") == [], f"Célula {idx} contém outputs antigos congelados"
        codigo_completo.append(src)

    texto_codigo = "\n".join(codigo_completo)
    for proibido in tokens_banidos:
        assert proibido not in texto_codigo, f"Token legado banido ainda presente: {proibido}"

    for obrigatorio in (
        "resolver_repo_root",
        "anotacoes_teste",
        "mask_foto_roi_fixa",
        "mask_foto_yolo_sam",
        "selecionar_deteccao_temporal",
        "espcn_x4_",
        "yolov8n_pluma_",
    ):
        assert obrigatorio in texto_codigo, f"Elemento obrigatório ausente: {obrigatorio}"

    conclusao_md = "".join(nb["cells"][-1]["source"])
    for pq in ("PQ-01", "PQ-02", "PQ-03", "PQ-04", "PQ-05"):
        assert pq in conclusao_md, f"Pergunta {pq} não respondida na conclusão final"


def test_pontos_guia_foto_e_filtro_tracker_temporal():
    """Verifica pontos guia da Seção 7.2 e regras de borda/corte do tracker da Seção 8."""
    import math

    nb = json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))

    # 1. Conferir pontos guia explícitos na Seção 7.2
    c12_src = "".join(next(c["source"] for c in nb["cells"] if c.get("id") == "c12_foto_e_gaussiano"))
    assert "pontos_positivos_rel_wh" in c12_src and "(0.15, 0.55)" in c12_src and "(0.45, 0.25)" in c12_src
    assert "pontos_negativos_rel_wh" in c12_src and "(0.65, 0.82)" in c12_src and "(0.85, 0.45)" in c12_src

    # 2. Extrair funções puras de geometria/tracker e testar comportamento em bordas e cortes
    ns = {"math": math}
    for cid, nomes in (
        ("c09_yolo_code", {"calcular_iou_bbox", "selecionar_prompt_yolo"}),
        ("c17_temporal_code", {"caixa_borda_degenerada", "selecionar_deteccao_temporal"}),
    ):
        src = "".join(next(c["source"] for c in nb["cells"] if c.get("id") == cid))
        fns = [no for no in ast.parse(src).body if isinstance(no, ast.FunctionDef) and no.name in nomes]
        exec(compile(ast.Module(body=fns, type_ignores=[]), cid, "exec"), ns)

    forma_hd = (1080, 1920, 3)
    faixa_borda_esq = [0, 480, 207, 920]      # Falso positivo estreito colado à esquerda na Tomada 1
    pluma_central = [460, 20, 1310, 680]      # Pluma real no centro do quadro

    assert ns["caixa_borda_degenerada"](faixa_borda_esq, forma_hd) is True
    assert ns["caixa_borda_degenerada"](pluma_central, forma_hd) is False

    # Mesmo com score maior na faixa lateral, o tracker descarta a borda e escolhe a pluma central
    preds = [(faixa_borda_esq, 0.72), (pluma_central, 0.51)]
    caixa_sel, conf_sel, consistente = ns["selecionar_deteccao_temporal"](preds, forma_hd, caixa_ant=None)
    assert caixa_sel == pluma_central
    assert conf_sel == 0.51
    assert consistente is True

    # Em corte de tomada (houve_corte=True), caixa_ant antiga não contamina o novo quadro
    caixa_tomada_anterior = [1200, 50, 1850, 600]
    pluma_nova_tomada = [300, 40, 1050, 620]
    caixa_pos_corte, _, ok_corte = ns["selecionar_deteccao_temporal"](
        [(pluma_nova_tomada, 0.58)], forma_hd, caixa_ant=caixa_tomada_anterior, houve_corte=True
    )
    assert caixa_pos_corte == pluma_nova_tomada
    assert ok_corte is True


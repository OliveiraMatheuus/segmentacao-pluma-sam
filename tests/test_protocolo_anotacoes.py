"""Testa as funções do notebook sem executar células de ajuste ou inferência."""

import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock


try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = np = None


NOTEBOOK = (
    Path(__file__).resolve().parents[1]
    / "notebooks" / "Projeto_Final_Deteccao_Analise_Pluma.ipynb"
)


def carregar_funcoes(nomes, **contexto):
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    for indice, celula in enumerate(notebook["cells"], start=1):
        if celula["cell_type"] != "code":
            continue
        origem = f"{NOTEBOOK.name}, célula {indice}"
        codigo = "".join(celula["source"])
        compile(codigo, origem, "exec")
        for no in ast.parse(codigo).body:
            if isinstance(no, ast.FunctionDef) and no.name in nomes:
                trecho = ast.Module(body=[no], type_ignores=[])
                exec(compile(trecho, origem, "exec"), contexto)
    if nomes - contexto.keys():
        raise AssertionError(f"Funções ausentes: {nomes - contexto.keys()}")
    return contexto


class ProtocoloTest(unittest.TestCase):
    def setUp(self):
        self.amostras = [
            {"image_id": "positiva", "split": "test", "sha256_imagem": "p", "resolucao": "10x10"},
            {"image_id": "negativa", "split": "test", "sha256_imagem": "n", "resolucao": "10x10"},
        ]
        self.poligono = [[(2, 2), (5, 2), (5, 5), (2, 5)]]
        self.funcoes = carregar_funcoes(
            {
                "carregar_revisoes", "salvar_revisao", "validar_poligonos", "ler_revisao", "revisao_positiva",
                "arquivo_revisao", "revisoes_de_trabalho", "token_revisao", "digest",
                "exigir_revisoes_teste", "rasterizar_revisao", "caixa_da_mascara",
                "calcular_iou_bbox", "contabilizar_deteccoes", "avaliar_segmentacao", "atributos_sem_mascara",
                "metricas_mascara", "gravar_rotulo_yolo", "normalizar_caixa",
                "preparar_rotulos_ajuste", "sha256_arquivo", "verificar_imagens_yolo",
            },
            datetime=datetime, timezone=timezone, np=np if np is not None else Mock(nan=float("nan")),
            cv2=cv2, hashlib=hashlib, sha256=hashlib.sha256, json=json,
            extrair_atributos_visuais=Mock(return_value={}),
        )
        self.revisoes = {
            amostra["image_id"]: {
                "status": "revisada_manual", "revisor": "fixture",
                "revisada_em_utc": "2026-01-01T00:00:00+00:00",
                "split": "test", "sha256_imagem": amostra["sha256_imagem"],
                "poligonos": self.poligono if amostra["image_id"] == "positiva" else [],
            }
            for amostra in self.amostras
        }

    def test_revisoes_validas_incluem_negativo_explicito(self):
        exigir = self.funcoes["exigir_revisoes_teste"]
        self.assertEqual(exigir(self.amostras, self.revisoes), self.revisoes)

    def test_revisao_ausente_automatica_ou_desatualizada_bloqueia_teste(self):
        exigir = self.funcoes["exigir_revisoes_teste"]
        for mudanca in (None, {"status": "caixa_automatica"}, {"sha256_imagem": "antigo"}):
            revisoes = self.revisoes.copy()
            if mudanca is None:
                revisoes.pop("negativa")
            else:
                revisoes["negativa"] = {**revisoes["negativa"], **mudanca}
            with self.subTest(mudanca=mudanca), self.assertRaisesRegex(ValueError, "negativa"):
                exigir(self.amostras, revisoes)

    def test_poligono_fora_da_imagem_ou_sem_area(self):
        validar = self.funcoes["validar_poligonos"]
        for poligonos in ([[(0, 0), (10, 1), (2, 2)]], [[(0, 0), (1, 1), (2, 2)]]):
            with self.assertRaises(ValueError):
                validar(poligonos, 10, 10)

    def test_salvar_revisao_registra_autoria_e_respeita_congelamento(self):
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "anotacoes_revisadas.json"
            protocolo = Path(pasta) / "protocolo_teste_yolo.json"
            self.funcoes.update(
                CAMINHO_REVISOES=caminho, PROTOCOLO_TESTE=protocolo,
                BASE_DIR=caminho.parent, MODO="NOVO_EXPERIMENTO", ID_EXECUCAO="fixture",
                amostras_por_id={amostra["image_id"]: amostra for amostra in self.amostras},
                rasterizar_revisao=Mock(), atualizar_auditoria_revisoes=Mock(), print=Mock(),
            )
            salvar = self.funcoes["salvar_revisao"]
            salvar("negativa", "  fixture  ", [])
            self.funcoes["atualizar_auditoria_revisoes"].assert_called_once()
            registro = self.funcoes["carregar_revisoes"]()
            revisao = self.funcoes["ler_revisao"](self.amostras[1], registro)
            self.assertEqual(revisao["revisor"], "fixture")
            self.assertEqual(revisao["poligonos"], [])
            with self.assertRaisesRegex(RuntimeError, "Revisão mudou"):
                salvar("negativa", "outra_aba", [], esperado=self.funcoes["token_revisao"](None))
            protocolo.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "congeladas"):
                salvar("negativa", "outro", self.poligono)
            self.assertEqual(self.funcoes["carregar_revisoes"](), registro)

    def test_yolo_sem_deteccao_e_falso_positivo(self):
        avaliar = self.funcoes["contabilizar_deteccoes"]
        caixa = [2, 2, 6, 6]
        self.assertEqual([r["resultado"] for r in avaliar(caixa, [], 0.5)], ["FN"])
        self.assertEqual([r["resultado"] for r in avaliar(None, [(caixa, 0.9)], 0.5)], ["FP"])
        self.assertEqual([r["resultado"] for r in avaliar(None, [], 0.5)], ["TN"])
        self.assertEqual(
            [r["resultado"] for r in avaliar(caixa, [([7, 7, 9, 9], 0.9)], 0.5)], ["FP", "FN"],
        )
        self.assertEqual(
            [r["resultado"] for r in avaliar(caixa, [(caixa, 0.9), (caixa, 0.7)], 0.5)], ["TP", "FP"],
        )

    def test_sam_a_sem_yolo_nao_chama_segmentador(self):
        segmentar = Mock()
        ref = {"caixa": [2, 2, 6, 6], "mascara": None}
        resultado = self.funcoes["avaliar_segmentacao"](None, ref, None, "A", segmentar)
        self.assertEqual((resultado["status"], resultado["iou"], resultado["dice"]),
                         ("sem_deteccao_yolo", 0.0, 0.0))
        segmentar.assert_not_called()

    def test_sam_a_registra_fp_e_b_nao_segmenta_negativo(self):
        caixa_predita = [1, 1, 5, 5]
        ref = {"caixa": None, "mascara": object()}
        mascara = Mock()
        mascara.any.return_value = True
        segmentar = Mock(return_value=(mascara, None, None, None))
        self.funcoes["metricas_mascara"] = Mock(return_value=(0.0, 0.0))
        avaliar = self.funcoes["avaliar_segmentacao"]
        a = avaliar(None, ref, caixa_predita, "A", segmentar)
        b = avaliar(None, ref, caixa_predita, "B", segmentar)
        self.assertEqual(a["status"], "falso_positivo_yolo")
        self.assertTrue(a["mascara_predita"])
        self.assertEqual(b["status"], "negativo_sem_caixa_revisada")
        segmentar.assert_called_once_with(None, caixa_predita, revisar_contorno=True)

    def test_sam_b_usa_apenas_caixa_revisada(self):
        caixa, caixa_yolo = [2, 2, 6, 6], [0, 0, 5, 5]
        ref = {"caixa": caixa, "mascara": object()}
        segmentar = Mock(return_value=(Mock(), None, None, None))
        self.funcoes["metricas_mascara"] = Mock(return_value=(0.5, 2/3))
        self.funcoes["avaliar_segmentacao"](None, ref, caixa_yolo, "B", segmentar)
        segmentar.assert_called_once_with(None, caixa, revisar_contorno=True)

    def test_preparacao_do_ajuste_exclui_teste(self):
        with TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            amostras = []
            hashes = {}
            for split in ("train", "val", "test"):
                for tipo in ("images", "labels"):
                    (raiz / tipo / split).mkdir(parents=True)
                for sufixo, caixa in (("p", [0.5, 0.5, 0.2, 0.2]), ("n", [])):
                    image_id = f"{split}_{sufixo}"
                    imagem = raiz / "images" / split / f"{image_id}.png"
                    imagem.write_bytes(image_id.encode())
                    hashes[image_id] = hashlib.sha256(imagem.read_bytes()).hexdigest()
                    amostras.append({
                        "image_id": image_id, "split": split, "bbox_norm": caixa,
                        "origem_rotulo_inicial": "caixa_automatica" if caixa else "negativo_catalogado",
                    })
            self.funcoes.update(
                RAIZ_YOLO=raiz, DIRS={"yolo_dataset": raiz},
                registros_metadados=amostras, sha256_png_por_id=hashes,
            )
            preparar = self.funcoes["preparar_rotulos_ajuste"]
            inventario = preparar(amostras, {})
            self.assertEqual({linha["split"] for linha in inventario}, {"train", "val"})
            self.assertEqual({linha["tipo"] for linha in inventario}, {"pseudo_rotulo"})
            self.assertEqual(list((raiz / "labels" / "test").iterdir()), [])
            self.assertEqual((raiz / "labels" / "train" / "train_n.txt").read_text(), "")
            (raiz / "images" / "train" / "test_p.png").write_bytes(b"teste")
            with self.assertRaisesRegex(ValueError, "divergiram"):
                preparar(amostras, {})

    @unittest.skipUnless(np is not None, "requer OpenCV e NumPy")
    def test_mascara_humana_caixa_e_metricas(self):
        mascara = self.funcoes["rasterizar_revisao"](self.poligono, 10, 10)
        self.assertEqual(self.funcoes["caixa_da_mascara"](mascara), [2, 2, 6, 6])
        metade = mascara.copy()
        metade[:, :4] = False
        vazio = np.zeros_like(mascara)
        metricas = self.funcoes["metricas_mascara"]
        self.assertEqual(metricas(metade, mascara), (0.5, 2/3))
        self.assertEqual(metricas(mascara, vazio), (0.0, 0.0))
        self.assertEqual(metricas(vazio, vazio), (None, None))


if __name__ == "__main__":
    unittest.main()

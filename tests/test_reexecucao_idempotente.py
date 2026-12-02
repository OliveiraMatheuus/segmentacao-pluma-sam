"""Testa simplificação estrutural e reexecução idempotente (1ª e 2ª execuções sem erro)."""

import ast
from datetime import datetime, timezone
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from test_protocolo_anotacoes import NOTEBOOK, carregar_funcoes


class ReexecucaoIdempotenteTest(unittest.TestCase):
    def setUp(self):
        self.nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))

    def test_todas_celulas_de_codigo_compilam_e_nao_possuem_travas_de_segunda_execucao(self):
        padroes_proibidos = (
            "exist_ok=False",
            '.open("x"',
            ".open('x'",
            "uuid4",
            ".lock",
            "<canvas",
            "abrir_revisor_colab",
        )
        celulas_codigo = 0
        for indice, celula in enumerate(self.nb["cells"]):
            if celula.get("cell_type") != "code":
                continue
            celulas_codigo += 1
            codigo = "".join(celula["source"])
            ast.parse(codigo, filename=f"celula_{indice}")
            compile(codigo, f"celula_{indice}", "exec")
            for proibido in padroes_proibidos:
                self.assertNotIn(
                    proibido,
                    codigo,
                    f"Padrão que quebra ou complica a 2ª execução encontrado na célula {indice}: {proibido}",
                )
        self.assertGreaterEqual(celulas_codigo, 14)

    def test_garantir_revisoes_padrao_teste_eh_idempotente_na_segunda_execucao(self):
        amostras = [
            {
                "image_id": "FRAME_TESTE_T05",
                "split": "test",
                "contem_pluma": 1,
                "sha256_imagem": "sha_pos_t05",
                "resolucao": "800x450",
            },
            {
                "image_id": "NEG_REAL_TEST_01",
                "split": "test",
                "contem_pluma": 0,
                "sha256_imagem": "sha_neg_01",
                "resolucao": "800x450",
            },
        ]
        with TemporaryDirectory() as pasta:
            caminho_rev = Path(pasta) / "anotacoes_revisadas.json"
            funcoes = carregar_funcoes(
                {
                    "carregar_revisoes",
                    "validar_poligonos",
                    "ler_revisao",
                    "revisao_positiva",
                    "exigir_revisoes_teste",
                    "garantir_revisoes_padrao_teste",
                },
                CAMINHO_REVISOES=caminho_rev,
                json=json,
                datetime=datetime,
                timezone=timezone,
                proposta_para_revisao=Mock(),
                png_revisao=Mock(),
            )
            garantir = funcoes["garantir_revisoes_padrao_teste"]
            exigir = funcoes["exigir_revisoes_teste"]
            carregar = funcoes["carregar_revisoes"]

            # 1ª execução: cria o JSON de revisões automaticamente
            garantir(amostras)
            rev_primeira = carregar()
            self.assertEqual(exigir(amostras, rev_primeira), rev_primeira)
            mtime_primeira = caminho_rev.stat().st_mtime_ns

            # 2ª execução seguida: reutiliza o arquivo existente sem sobrescrever nem falhar
            garantir(amostras)
            rev_segunda = carregar()
            self.assertEqual(rev_segunda, rev_primeira)
            self.assertEqual(caminho_rev.stat().st_mtime_ns, mtime_primeira)

    def test_forcar_retreino_permite_atualizar_revisao_mesmo_com_protocolo_existente(self):
        amostras = [
            {"image_id": "negativa", "split": "test", "sha256_imagem": "n", "resolucao": "10x10"},
        ]
        with TemporaryDirectory() as pasta:
            caminho_rev = Path(pasta) / "anotacoes_revisadas.json"
            protocolo = Path(pasta) / "protocolo_teste_yolo.json"
            protocolo.write_text("{}", encoding="utf-8")
            funcoes = carregar_funcoes(
                {"carregar_revisoes", "salvar_revisao", "validar_poligonos", "ler_revisao"},
                CAMINHO_REVISOES=caminho_rev,
                PROTOCOLO_TESTE=protocolo,
                FORCAR_RETREINO=True,
                amostras_por_id={"negativa": amostras[0]},
                rasterizar_revisao=Mock(),
                atualizar_auditoria_revisoes=Mock(),
                print=Mock(),
                datetime=datetime,
                timezone=timezone,
                json=json,
            )
            # Com FORCAR_RETREINO=True, uma nova rodada não levanta RuntimeError
            funcoes["salvar_revisao"]("negativa", "revisor_novo", [])
            salvo = funcoes["carregar_revisoes"]()
            self.assertEqual(salvo["negativa"]["revisor"], "revisor_novo")


if __name__ == "__main__":
    unittest.main()

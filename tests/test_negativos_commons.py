"""Testes de aquisição e separação dos negativos, sem rede ou treinamento."""

import ast
import hashlib
import io
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
import urllib.error
import urllib.request
from urllib.parse import unquote, urlparse

from test_protocolo_anotacoes import NOTEBOOK, carregar_funcoes


class NegativosCommonsTest(unittest.TestCase):
    def test_catalogo_tem_originais_distintos_e_quatro_categorias_por_particao(self):
        celula = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"][4]
        arvore = ast.parse("".join(celula["source"]))
        declaracao = next(
            no for no in arvore.body if isinstance(no, ast.Assign)
            and isinstance(no.targets[0], ast.Name) and no.targets[0].id == "CATALOGO_NEGATIVOS_REAIS"
        )
        contexto = {"DESCONHECIDO": "desconhecido"}
        exec(compile(ast.Module([declaracao], type_ignores=[]), "<catálogo>", "exec"), contexto)
        catalogo = contexto["CATALOGO_NEGATIVOS_REAIS"]
        self.assertEqual(len(catalogo), 12)
        for campo in ("amostra_id", "origem_id", "origem_grupo", "sha256_original_esperado"):
            self.assertEqual(len({r[campo] for r in catalogo}), len(catalogo), campo)
        for split in ("train", "val", "test"):
            categorias = [r["categoria_negativo"] for r in catalogo if r["split"] == split]
            self.assertCountEqual(categorias, ["nuvens", "chamine", "tanques", "porto"])
        for item in catalogo:
            self.assertRegex(item["sha256_original_esperado"], r"^[a-f0-9]{64}$")
            url = urlparse(item["url_download"])
            self.assertEqual((url.scheme, url.netloc), ("https", "upload.wikimedia.org"))
            self.assertNotIn("/thumb/", url.path)
            self.assertEqual(unquote(url.path.rsplit("/", 1)[-1]), item["arquivo"])

    def setUp(self):
        self.dados = b"original jpeg fixture"
        self.foto = {
            "origem_id": "Commons/fixture", "arquivo": "teste_negativo_commons.jpg", "split": "test",
            "url_fonte": "https://commons.wikimedia.org/wiki/File:fixture.jpg",
            "url_download": "https://upload.wikimedia.org/wikipedia/commons/a/ab/fixture.jpg",
            "sha256_original_esperado": hashlib.sha256(self.dados).hexdigest(),
        }
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.destino = Path(pasta.name) / self.foto["arquivo"]
        self.imagem = Mock(size=12)
        self.decoder = Mock(IMREAD_COLOR=1, error=ValueError)
        self.decoder.imdecode.return_value = self.imagem
        self.funcoes = carregar_funcoes(
            {"baixar_arquivo_seguro", "registrar_falha", "carregar_negativo_commons", "verificar_separacao"},
            hashlib=hashlib, Path=Path, urllib=urllib, shutil=shutil, cv2=self.decoder,
            np=Mock(uint8=8, frombuffer=lambda dados, dtype: dados),
            DIRS={"negativos_reais": self.destino.parent}, FALHAS_AQUISICAO=[],
            salvar_falhas_aquisicao=Mock(), DESCONHECIDO="desconhecido", print=Mock(),
            PARTICOES=("train", "val", "test"),
        )
        self.carregar = self.funcoes["carregar_negativo_commons"]

    def test_cache_com_miniatura_e_substituido_pelo_mesmo_original(self):
        self.destino.write_bytes(b"miniatura")
        with patch.object(urllib.request, "urlopen", return_value=io.BytesIO(self.dados)) as download:
            caminho, imagem = self.carregar(self.foto)
        self.assertEqual(caminho, self.destino)
        self.assertIs(imagem, self.imagem)
        self.assertEqual(caminho.read_bytes(), self.dados)
        self.assertFalse(caminho.with_name(caminho.name + ".part").exists())
        self.assertEqual(self.funcoes["FALHAS_AQUISICAO"][0]["etapa"], "integridade")
        self.assertEqual(download.call_args.args[0].full_url, self.foto["url_download"])

    def test_http_400_registra_url_e_nenhuma_amostra(self):
        url = self.foto["url_download"]
        erro = urllib.error.HTTPError(url, 400, "Use thumbnail sizes listed on w.wiki/GHai", {}, None)
        with patch.object(urllib.request, "urlopen", side_effect=erro):
            self.assertEqual(self.carregar(self.foto), (None, None))
        registro, = self.funcoes["FALHAS_AQUISICAO"]
        self.assertEqual((registro["etapa"], registro["url_tentativa"]), ("download", url))
        self.assertIn("HTTP Error 400", registro["motivo"])
        self.assertFalse(self.destino.exists())
        self.decoder.imdecode.assert_not_called()

    def test_download_com_hash_correto_mas_sem_decodificacao_fica_fora(self):
        self.decoder.imdecode.return_value = None
        with patch.object(urllib.request, "urlopen", return_value=io.BytesIO(self.dados)):
            self.assertEqual(self.carregar(self.foto), (None, None))
        self.assertFalse(self.destino.exists())
        registro, = self.funcoes["FALHAS_AQUISICAO"]
        self.assertEqual(registro["etapa"], "decodificação")

    def test_download_com_hash_incorreto_fica_fora(self):
        with patch.object(urllib.request, "urlopen", return_value=io.BytesIO(b"outro jpeg")):
            self.assertEqual(self.carregar(self.foto), (None, None))
        self.assertFalse(self.destino.exists())
        registro, = self.funcoes["FALHAS_AQUISICAO"]
        self.assertEqual(registro["etapa"], "integridade")
        self.decoder.imdecode.assert_not_called()

    def test_hash_original_repetido_em_outra_particao_bloqueia_dataset(self):
        origens = [{"sha256_origem": "mesmo-negativo", "split": split} for split in ("train", "test")]
        with self.assertRaisesRegex(ValueError, "Vazamento"):
            self.funcoes["verificar_separacao"](origens, ("sha256_origem",))


if __name__ == "__main__":
    unittest.main()

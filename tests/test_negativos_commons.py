"""Testes de aquisição e separação dos negativos, sem rede ou treinamento."""

import ast
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime, parsedate_to_datetime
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
from urllib.parse import quote, unquote, urlparse, urlsplit

from test_protocolo_anotacoes import NOTEBOOK, carregar_funcoes


class NegativosCommonsTest(unittest.TestCase):
    def test_catalogo_tem_originais_distintos_e_quatro_categorias_por_particao(self):
        celulas = json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]
        declaracao = None
        for celula in celulas:
            if celula.get("cell_type") != "code":
                continue
            arvore = ast.parse("".join(celula["source"]))
            declaracao = next(
                (
                    no for no in arvore.body if isinstance(no, ast.Assign)
                    and isinstance(no.targets[0], ast.Name) and no.targets[0].id == "CATALOGO_NEGATIVOS_REAIS"
                ),
                None,
            )
            if declaracao is not None:
                break
        self.assertIsNotNone(declaracao, "CATALOGO_NEGATIVOS_REAIS não encontrado no notebook.")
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
            pasta = NOTEBOOK.parent.parent / "data" / "raw" / "negativos"
            bruto = (pasta / item["arquivo"]).read_bytes()
            self.assertEqual(hashlib.sha256(bruto).hexdigest(), item["sha256_original_esperado"])
            atribuicoes = (pasta / "ATRIBUICOES.md").read_text(encoding="utf-8")
            self.assertIn(f"`{item['arquivo']}`", atribuicoes)
            self.assertIn(item["sha256_original_esperado"], atribuicoes)
        with patch.object(urllib.request, "urlopen") as download:
            for item in catalogo:
                self.funcoes["caminhos_locais_negativo"].return_value = [pasta / item["arquivo"]]
                caminho, imagem = self.carregar(item)
                self.assertEqual(caminho, pasta / item["arquivo"])
                self.assertIs(imagem, self.imagem)
        download.assert_not_called()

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
        self.agora = 0.0
        self.esperas = []

        def dormir(segundos):
            self.esperas.append(segundos)
            self.agora += segundos

        self.funcoes = carregar_funcoes(
            {"baixar_arquivo_seguro", "registrar_falha", "carregar_negativo_commons", "verificar_separacao",
             "validar_dataset",
             "url_github_raw", "url_github_negativo", "abrir_url_negativo", "segundos_retry_after"},
            hashlib=hashlib, Path=Path, urllib=urllib, shutil=shutil, cv2=self.decoder,
            np=Mock(uint8=8, frombuffer=lambda dados, dtype: dados),
            DIRS={"negativos_reais": self.destino.parent}, FALHAS_AQUISICAO=[],
            salvar_falhas_aquisicao=Mock(), DESCONHECIDO="desconhecido", print=Mock(),
            PARTICOES=("train", "val", "test"), CAMINHO_FALHAS="falhas_aquisicao.csv",
            caminhos_locais_negativo=Mock(return_value=[]),
            GITHUB_RAW_BASE="https://raw.githubusercontent.com/OliveiraMatheuus/segmentacao-pluma-sam/main",
            os=Mock(environ={}), quote=quote, urlsplit=urlsplit, HTTPError=urllib.error.HTTPError,
            monotonic=lambda: self.agora, sleep=dormir,
            INTERVALO_COMMONS=2, ESPERA_MAXIMA_COMMONS=60, TENTATIVAS_COMMONS=3,
            estado_commons={"proxima": 0.0, "suspenso": False},
            datetime=datetime, timezone=timezone, parsedate_to_datetime=parsedate_to_datetime,
        )
        self.carregar = self.funcoes["carregar_negativo_commons"]
        self.github = self.funcoes["url_github_negativo"](self.foto["arquivo"])
        self.original = self.foto["url_download"]

    def erro_http(self, url, codigo, headers=None):
        return urllib.error.HTTPError(url, codigo, "fixture", headers or {}, None)

    def test_cache_com_miniatura_e_substituido_pelo_mesmo_original(self):
        self.destino.write_bytes(b"miniatura")
        with patch.object(urllib.request, "urlopen", return_value=io.BytesIO(self.dados)) as download:
            caminho, imagem = self.carregar(self.foto)
        self.assertEqual(caminho, self.destino)
        self.assertIs(imagem, self.imagem)
        self.assertEqual(caminho.read_bytes(), self.dados)
        self.assertFalse(caminho.with_name(caminho.name + ".part").exists())
        self.assertEqual(self.funcoes["FALHAS_AQUISICAO"][0]["etapa"], "integridade")
        self.assertEqual(download.call_args.args[0].full_url, self.github)

    def test_arquivo_local_valido_dispensa_rede(self):
        local = self.destino.with_name("arquivo_no_repo.jpg")
        local.write_bytes(self.dados)
        self.funcoes["caminhos_locais_negativo"].return_value = [local]
        with patch.object(urllib.request, "urlopen") as download:
            self.assertEqual(self.carregar(self.foto), (local, self.imagem))
        download.assert_not_called()

    def test_github_tem_prioridade_sobre_wikimedia(self):
        with patch.object(urllib.request, "urlopen", return_value=io.BytesIO(self.dados)) as download:
            self.assertEqual(self.carregar(self.foto), (self.destino, self.imagem))
        self.assertEqual([c.args[0].full_url for c in download.call_args_list], [self.github])
        self.assertEqual(self.esperas, [])

    def test_retry_after_do_wikimedia_respeita_espera_e_intervalo(self):
        with patch.object(urllib.request, "urlopen", side_effect=[
            self.erro_http(self.github, 404), self.erro_http(self.original, 429, {"Retry-After": "7"}),
            io.BytesIO(self.dados),
        ]) as download:
            self.assertEqual(self.carregar(self.foto), (self.destino, self.imagem))
        self.assertEqual([c.args[0].full_url for c in download.call_args_list],
                         [self.github, self.original, self.original])
        self.assertEqual(self.esperas, [7])
        self.assertIn("429", self.funcoes["FALHAS_AQUISICAO"][-1]["motivo"])
        abrir = self.funcoes["abrir_url_negativo"]
        with patch.object(urllib.request, "urlopen", return_value=io.BytesIO(self.dados)):
            abrir(urllib.request.Request(self.original), 30, Mock()).close()
        self.assertEqual(self.esperas, [7, 2])

    def test_retry_after_data_http_ausente_e_invalido(self):
        segundos = self.funcoes["segundos_retry_after"]
        data_http = format_datetime(datetime.now(timezone.utc) + timedelta(seconds=30), usegmt=True)
        self.assertGreater(segundos(data_http, 5), 27)
        self.assertEqual(segundos("indisponível", 5), 5)
        self.assertEqual(segundos(None, 10), 10)

    def test_retry_after_longo_suspende_fallback_sem_novas_requisicoes(self):
        with patch.object(urllib.request, "urlopen", side_effect=[
            self.erro_http(self.github, 404), self.erro_http(self.original, 429, {"Retry-After": "90"}),
            self.erro_http(self.github, 404),
        ]) as download:
            self.assertEqual(self.carregar(self.foto), (None, None))
            self.assertEqual(self.carregar(self.foto), (None, None))
        self.assertEqual([c.args[0].full_url for c in download.call_args_list],
                         [self.github, self.original, self.github])
        self.assertEqual(self.esperas, [])

    def test_429_repetido_tem_limite_compartilhado(self):
        with patch.object(urllib.request, "urlopen", side_effect=[
            self.erro_http(self.github, 404), *[self.erro_http(self.original, 429) for _ in range(3)],
        ]) as download:
            self.assertEqual(self.carregar(self.foto), (None, None))
        self.assertEqual(download.call_count, 4)
        self.assertEqual(self.esperas, [5, 10])
        self.assertTrue(self.funcoes["estado_commons"]["suspenso"])

    def test_http_400_registra_url_e_nenhuma_amostra(self):
        url = self.foto["url_download"]
        erro = urllib.error.HTTPError(url, 400, "Use thumbnail sizes listed on w.wiki/GHai", {}, None)
        with patch.object(urllib.request, "urlopen", side_effect=[self.erro_http(self.github, 404), erro]):
            self.assertEqual(self.carregar(self.foto), (None, None))
        registro = self.funcoes["FALHAS_AQUISICAO"][-1]
        self.assertEqual((registro["etapa"], registro["url_tentativa"]), ("download", url))
        self.assertIn("HTTP Error 400", registro["motivo"])
        self.assertFalse(self.destino.exists())
        self.decoder.imdecode.assert_not_called()

    def test_download_com_hash_correto_mas_sem_decodificacao_fica_fora(self):
        self.decoder.imdecode.return_value = None
        with patch.object(urllib.request, "urlopen", side_effect=[io.BytesIO(self.dados), io.BytesIO(self.dados)]):
            self.assertEqual(self.carregar(self.foto), (None, None))
        self.assertFalse(self.destino.exists())
        self.assertEqual([r["etapa"] for r in self.funcoes["FALHAS_AQUISICAO"]],
                         ["decodificação", "decodificação"])

    def test_download_com_hash_incorreto_fica_fora(self):
        with patch.object(urllib.request, "urlopen", side_effect=[
            io.BytesIO(b"outro jpeg"), io.BytesIO(b"outro jpeg"),
        ]):
            self.assertEqual(self.carregar(self.foto), (None, None))
        self.assertFalse(self.destino.exists())
        self.assertEqual([r["etapa"] for r in self.funcoes["FALHAS_AQUISICAO"]],
                         ["integridade", "integridade"])
        self.decoder.imdecode.assert_not_called()

    def test_hash_original_repetido_em_outra_particao_bloqueia_dataset(self):
        origens = [{"sha256_origem": "mesmo-negativo", "split": split} for split in ("train", "test")]
        with self.assertRaisesRegex(ValueError, "Vazamento"):
            self.funcoes["verificar_separacao"](origens, ("sha256_origem",))

    def test_validacao_sem_negativos_ainda_interrompe_dataset(self):
        amostras = []
        for split, classes in (("train", (0, 1)), ("val", (1,)), ("test", (0, 1))):
            for classe in classes:
                nome = f"{split}_{classe}"
                amostras.append({
                    "split": split, "contem_pluma": classe, "image_id": nome,
                    "origem_id": nome, "origem_grupo": nome, "sha256_origem": nome,
                    "sha256_imagem": nome, "sequencia_id": nome,
                })
        with self.assertRaisesRegex(ValueError, "sem positivos ou negativos: val"):
            self.funcoes["validar_dataset"](amostras, amostras)


if __name__ == "__main__":
    unittest.main()

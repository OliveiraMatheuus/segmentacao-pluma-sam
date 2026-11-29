"""Exercita a comparação pareada sem carregar checkpoints ou executar modelos."""

import math
import unittest
from unittest.mock import Mock

from test_protocolo_anotacoes import carregar_funcoes, cv2, np


class SuperResolucaoTest(unittest.TestCase):
    def setUp(self):
        self.funcoes = carregar_funcoes(
            {
                "metadados_ajuste_espcn", "verificar_ficha_espcn", "preparar_entrada_sr",
                "aplicar_metodo_sr", "reprojetar_caixa_sr", "reprojetar_mascara_sr",
                "calcular_ssim_gray", "avaliar_fidelidade_sr", "calcular_iou_bbox",
                "contabilizar_deteccoes", "calcular_map_sr", "avaliar_variante_sr",
            },
            FATOR_SR=4, SEED=42, cv2=cv2, np=np if np is not None else Mock(), math=math,
            PARAMETROS_TESTE={"conf_operacional": 0.25, "iou_associacao": 0.5},
        )

    def test_ficha_rejeita_fator_ou_hash_divergente_e_exclui_teste(self):
        amostras = [
            {"split": "train", "image_id": "t", "sha256_imagem": "hash-t"},
            {"split": "test", "image_id": "x", "sha256_imagem": "hash-x"},
        ]
        ajuste = self.funcoes["metadados_ajuste_espcn"](amostras)
        self.assertEqual(ajuste["amostras_train"], {"t": "hash-t"})
        self.assertEqual(ajuste["fator"], 4)
        ficha = {
            "ajuste": ajuste, "sha256_pesos": "registrado",
            "torch_ajuste": "fixture", "opencv_ajuste": "fixture",
        }
        verificar = self.funcoes["verificar_ficha_espcn"]
        verificar(ficha, ajuste, "registrado")
        with self.assertRaises(ValueError):
            verificar(ficha, {**ajuste, "fator": 2}, "registrado")
        with self.assertRaises(ValueError):
            verificar(ficha, ajuste, "trocado")

    def test_caixa_retorna_a_grade_original_em_ambos_os_sentidos(self):
        reprojetar = self.funcoes["reprojetar_caixa_sr"]
        caixa = [9.0, 10.0, 30.0, 35.0]
        maior = [36.0, 40.0, 120.0, 140.0]
        self.assertEqual(reprojetar(maior, (240, 320), (60, 80)), caixa)
        menor = [2.25, 2.5, 7.5, 8.75]
        self.assertEqual(reprojetar(menor, (15, 20), (60, 80)), caixa)
        self.assertEqual(reprojetar([-1, -1, 52, 102], (100, 50), (60, 80)), [0, 0, 80, 60])
        self.assertIsNone(reprojetar([100, 20, 101, 24], (100, 50), (60, 80)))
        self.assertIsNone(reprojetar(None, (60, 80), (60, 80)))

    def test_metodos_dividem_a_entrada_e_usam_interpolacoes_puras(self):
        cv = Mock()
        cv.INTER_AREA, cv.INTER_CUBIC, cv.INTER_LANCZOS4 = range(3)
        self.funcoes["cv2"] = cv
        imagem = Mock(shape=(60, 80, 3))
        reduzida = Mock(shape=(15, 20, 3))
        cv.resize.return_value = reduzida
        preparar = self.funcoes["preparar_entrada_sr"]
        aplicar = self.funcoes["aplicar_metodo_sr"]
        self.assertIs(preparar(imagem, "resolucao_disponivel"), imagem)
        self.assertIs(preparar(imagem, "degradacao_sintetica"), reduzida)
        cv.resize.assert_called_once_with(imagem, (20, 15), interpolation=cv.INTER_AREA)
        self.assertIs(aplicar(reduzida, "Original (sem SR)"), reduzida)
        for metodo, interpolacao in (("Bicúbica", cv.INTER_CUBIC), ("Lanczos", cv.INTER_LANCZOS4)):
            aplicar(reduzida, metodo)
            cv.resize.assert_called_with(reduzida, (80, 60), interpolation=interpolacao)

    def test_map_inclui_falso_positivo_classe_unica_e_coorte_completa(self):
        calcular = self.funcoes["calcular_map_sr"]
        caixa = [0, 0, 100, 100]
        referencias = {"positiva": caixa, "negativa": None}
        self.assertEqual(calcular(referencias, {"positiva": [], "negativa": []}), (0, 0))
        self.assertEqual(calcular(referencias, {"positiva": [(caixa, 0.8)], "negativa": []}), (1, 1))
        predicoes = {"positiva": [(caixa, 0.8)], "negativa": [(caixa, 0.9)]}
        self.assertEqual(calcular(referencias, predicoes), (0.5, 0.5))
        parciais = {"positiva": [([0, 0, 70, 100], 0.8)], "negativa": []}
        self.assertEqual(calcular(referencias, parciais), (1.0, 0.5))
        with self.assertRaises(ValueError):
            calcular(referencias, {"positiva": [(caixa, 0.8)]})

    def test_coorte_positiva_e_negativa_preserva_ausencia_e_falso_positivo(self):
        caixa = [2, 2, 6, 6]
        self.funcoes["inferir_variante_sr"] = Mock(return_value=(None, [], None, {}))
        avaliar = self.funcoes["avaliar_variante_sr"]
        imagem = Mock(shape=(60, 80, 3))
        self.funcoes["inferir_variante_sr"].return_value = (imagem, [], None, {})
        positiva, *_ = avaliar(
            imagem, imagem, {"caixa": caixa, "mascara": None},
            "resolucao_disponivel", "Original (sem SR)",
        )
        self.assertEqual((positiva["FN"], positiva["IoU"], positiva["Dice"]), (1, 0, 0))
        self.assertEqual(positiva["status"], "sem_deteccao_yolo")
        mascara = Mock()
        mascara.any.return_value = True
        self.funcoes["metricas_mascara"] = Mock(return_value=(0.0, 0.0))
        self.funcoes["inferir_variante_sr"].return_value = (imagem, [(caixa, 0.9)], mascara, {})
        negativa, *_ = avaliar(
            imagem, imagem, {"caixa": None, "mascara": None},
            "resolucao_disponivel", "ESPCN",
        )
        self.assertEqual((negativa["FP"], negativa["FN"]), (1, 0))
        self.assertEqual(negativa["status"], "falso_positivo_yolo")

    def test_fidelidade_sem_par_alinhado_nao_calcula(self):
        avaliar = self.funcoes["avaliar_fidelidade_sr"]
        self.assertEqual(avaliar(None, None, "resolucao_disponivel", "ESPCN"), (None, None))
        self.assertEqual(avaliar(None, None, "degradacao_sintetica", "Original (sem SR)"), (None, None))
        with self.assertRaises(ValueError):
            avaliar(Mock(shape=(2, 3, 3)), Mock(shape=(4, 6, 3)), "degradacao_sintetica", "ESPCN")

    @unittest.skipUnless(np is not None, "requer OpenCV e NumPy")
    def test_mascara_e_qualidade_em_grade_conhecida(self):
        original = np.zeros((6, 8), dtype=bool)
        original[2:4, 3:5] = True
        ampliada = original.repeat(4, axis=0).repeat(4, axis=1)
        reprojetar = self.funcoes["reprojetar_mascara_sr"]
        np.testing.assert_array_equal(reprojetar(ampliada, ampliada.shape, original.shape), original)
        com_erro = np.zeros((12, 12, 3), dtype=np.uint8)
        referencia = np.ones_like(com_erro)
        psnr, ssim = self.funcoes["avaliar_fidelidade_sr"](
            com_erro, referencia, "degradacao_sintetica", "Bicúbica",
        )
        self.assertAlmostEqual(psnr, 20 * math.log10(255))
        self.assertLess(ssim, 1)


if __name__ == "__main__":
    unittest.main()

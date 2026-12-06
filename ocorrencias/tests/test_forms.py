from datetime import date, timedelta

from django.test import TestCase
from django.utils import timezone

from ocorrencias.forms import FiltroHistoricoForm, OcorrenciaForm
from ocorrencias.models import TipoOcorrencia


def agora_formatado(delta_horas=0):
    momento = timezone.localtime() + timedelta(hours=delta_horas)
    return momento.strftime("%Y-%m-%dT%H:%M")


class OcorrenciaFormTest(TestCase):
    def setUp(self):
        self.tipo = TipoOcorrencia.objects.create(nome="Furto")

    def dados_validos(self):
        return {
            "rua": "Rua das Acácias",
            "ponto_referencia": "Em frente à padaria",
            "data_hora": agora_formatado(-1),
            "tipo": self.tipo.pk,
            "descricao": "Bolsa levada da calçada.",
        }

    def test_formulario_valido(self):
        form = OcorrenciaForm(self.dados_validos())
        self.assertTrue(form.is_valid(), form.errors)

    def test_rua_vazia_e_rejeitada_com_mensagem_clara(self):
        dados = self.dados_validos()
        dados["rua"] = ""
        form = OcorrenciaForm(dados)
        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["rua"], ["Informe a rua para enviar."])

    def test_data_futura_e_rejeitada(self):
        dados = self.dados_validos()
        dados["data_hora"] = agora_formatado(48)
        form = OcorrenciaForm(dados)
        self.assertFalse(form.is_valid())
        self.assertIn("data_hora", form.errors)

    def test_descricao_acima_de_500_caracteres_e_rejeitada(self):
        dados = self.dados_validos()
        dados["descricao"] = "a" * 501
        form = OcorrenciaForm(dados)
        self.assertFalse(form.is_valid())
        self.assertIn("descricao", form.errors)

    def test_tipo_inativo_nao_e_aceito(self):
        inativo = TipoOcorrencia.objects.create(nome="Antigo", ativo=False)
        dados = self.dados_validos()
        dados["tipo"] = inativo.pk
        form = OcorrenciaForm(dados)
        self.assertFalse(form.is_valid())
        self.assertIn("tipo", form.errors)

    def test_referencia_e_descricao_sao_opcionais(self):
        dados = self.dados_validos()
        dados["ponto_referencia"] = ""
        dados["descricao"] = ""
        form = OcorrenciaForm(dados)
        self.assertTrue(form.is_valid(), form.errors)


class FiltroHistoricoFormTest(TestCase):
    def test_filtros_vazios_sao_validos(self):
        self.assertTrue(FiltroHistoricoForm({}).is_valid())

    def test_data_inicial_depois_da_final_e_rejeitada(self):
        form = FiltroHistoricoForm(
            {
                "data_inicial": date(2026, 10, 25),
                "data_final": date(2026, 10, 20),
            }
        )
        self.assertFalse(form.is_valid())
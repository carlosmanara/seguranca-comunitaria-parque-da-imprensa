from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from ocorrencias.models import Ocorrencia, TipoOcorrencia


def agora_formatado(delta_horas=0):
    momento = timezone.localtime() + timedelta(hours=delta_horas)
    return momento.strftime("%Y-%m-%dT%H:%M")


class RegistroIntegracaoTest(TestCase):
    def setUp(self):
        self.tipo = TipoOcorrencia.objects.create(nome="Furto")
        self.url = reverse("ocorrencias:registrar")

    def dados_validos(self):
        return {
            "rua": "Rua das Acácias",
            "ponto_referencia": "Em frente à padaria",
            "data_hora": agora_formatado(-1),
            "tipo": self.tipo.pk,
            "descricao": "Bolsa levada da calçada.",
        }

    def test_entrada_e_formulario_abrem_sem_login(self):
        self.assertEqual(self.client.get(reverse("ocorrencias:entrada")).status_code, 200)
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_registro_valido_grava_no_banco_e_confirma(self):
        resposta = self.client.post(self.url, self.dados_validos(), follow=True)
        self.assertEqual(Ocorrencia.objects.count(), 1)
        self.assertContains(resposta, "Ocorrência registrada com sucesso.")

    def test_registro_sem_rua_nao_grava_e_mostra_erro(self):
        dados = self.dados_validos()
        dados["rua"] = ""
        resposta = self.client.post(self.url, dados)
        self.assertEqual(Ocorrencia.objects.count(), 0)
        self.assertContains(resposta, "Informe a rua para enviar.")

    def test_registro_com_data_futura_nao_grava(self):
        dados = self.dados_validos()
        dados["data_hora"] = agora_formatado(48)
        self.client.post(self.url, dados)
        self.assertEqual(Ocorrencia.objects.count(), 0)


class HistoricoIntegracaoTest(TestCase):
    def setUp(self):
        self.url = reverse("ocorrencias:historico")
        self.usuario = User.objects.create_user(
            username="admin_teste", password="senha-ficticia-de-teste-123"
        )
        self.furto = TipoOcorrencia.objects.create(nome="Furto")
        self.suspeito = TipoOcorrencia.objects.create(nome="Atitude suspeita")
        agora = timezone.now()
        Ocorrencia.objects.create(
            rua="Rua das Acácias", data_hora=agora - timedelta(days=1), tipo=self.furto
        )
        Ocorrencia.objects.create(
            rua="Rua dos Ipês", data_hora=agora - timedelta(days=10), tipo=self.suspeito
        )

    def test_historico_sem_login_redireciona_para_a_entrada(self):
        resposta = self.client.get(self.url)
        self.assertEqual(resposta.status_code, 302)
        self.assertIn(reverse("ocorrencias:entrar"), resposta.url)

    def test_historico_com_login_lista_ocorrencias(self):
        self.client.force_login(self.usuario)
        resposta = self.client.get(self.url)
        self.assertContains(resposta, "Rua das Acácias")
        self.assertContains(resposta, "Rua dos Ipês")

    def test_historico_vem_da_mais_recente_para_a_mais_antiga(self):
        self.client.force_login(self.usuario)
        resposta = self.client.get(self.url)
        ruas = [o.rua for o in resposta.context["ocorrencias"]]
        self.assertEqual(ruas, ["Rua das Acácias", "Rua dos Ipês"])

    def test_filtro_por_rua(self):
        self.client.force_login(self.usuario)
        resposta = self.client.get(self.url, {"rua": "Acácias"})
        self.assertContains(resposta, "Rua das Acácias")
        self.assertNotContains(resposta, "Rua dos Ipês")

    def test_filtro_por_tipo(self):
        self.client.force_login(self.usuario)
        resposta = self.client.get(self.url, {"tipo": self.suspeito.pk})
        self.assertContains(resposta, "Rua dos Ipês")
        self.assertNotContains(resposta, "Rua das Acácias")

    def test_filtro_por_periodo(self):
        self.client.force_login(self.usuario)
        inicio = (timezone.localdate() - timedelta(days=3)).isoformat()
        resposta = self.client.get(self.url, {"data_inicial": inicio})
        self.assertContains(resposta, "Rua das Acácias")
        self.assertNotContains(resposta, "Rua dos Ipês")

    def test_filtros_combinados_sem_resultado_mostram_mensagem(self):
        self.client.force_login(self.usuario)
        resposta = self.client.get(
            self.url, {"rua": "Acácias", "tipo": self.suspeito.pk}
        )
        self.assertContains(resposta, "Nenhuma ocorrência encontrada.")

    def test_conteudo_digitado_e_escapado_contra_xss(self):
        Ocorrencia.objects.create(
            rua="<script>alert(1)</script>",
            data_hora=timezone.now(),
            tipo=self.furto,
        )
        self.client.force_login(self.usuario)
        resposta = self.client.get(self.url)
        self.assertNotContains(resposta, "<script>alert(1)</script>")
        self.assertContains(resposta, "&lt;script&gt;")


class AcessoIntegracaoTest(TestCase):
    def setUp(self):
        self.usuario = User.objects.create_user(
            username="admin_teste", password="senha-ficticia-de-teste-123"
        )

    def test_login_valido_leva_ao_historico(self):
        resposta = self.client.post(
            reverse("ocorrencias:entrar"),
            {"username": "admin_teste", "password": "senha-ficticia-de-teste-123"},
        )
        self.assertRedirects(resposta, reverse("ocorrencias:historico"))

    def test_login_invalido_mostra_mensagem_e_nao_entra(self):
        resposta = self.client.post(
            reverse("ocorrencias:entrar"),
            {"username": "admin_teste", "password": "errada"},
        )
        self.assertContains(resposta, "Usuário ou senha incorretos.")
        self.assertEqual(
            self.client.get(reverse("ocorrencias:historico")).status_code, 302
        )

    def test_sair_encerra_a_sessao(self):
        self.client.force_login(self.usuario)
        resposta = self.client.post(reverse("ocorrencias:sair"))
        self.assertRedirects(resposta, reverse("ocorrencias:entrada"))
        self.assertEqual(
            self.client.get(reverse("ocorrencias:historico")).status_code, 302
        )
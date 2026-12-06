from django.db.models import ProtectedError
from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone

from ocorrencias.models import Ocorrencia, TipoOcorrencia


class TipoOcorrenciaModelTest(TestCase):
    def test_str_retorna_o_nome(self):
        tipo = TipoOcorrencia.objects.create(nome="Furto")
        self.assertEqual(str(tipo), "Furto")

    def test_tipo_nasce_ativo(self):
        tipo = TipoOcorrencia.objects.create(nome="Furto")
        self.assertTrue(tipo.ativo)

    def test_nome_do_tipo_e_unico(self):
        TipoOcorrencia.objects.create(nome="Furto")
        with self.assertRaises(IntegrityError):
            TipoOcorrencia.objects.create(nome="Furto")


class OcorrenciaModelTest(TestCase):
    def setUp(self):
        self.tipo = TipoOcorrencia.objects.create(nome="Veículo suspeito")

    def test_str_mostra_tipo_e_rua(self):
        ocorrencia = Ocorrencia.objects.create(
            rua="Rua das Acácias",
            data_hora=timezone.now(),
            tipo=self.tipo,
        )
        self.assertIn("Veículo suspeito", str(ocorrencia))
        self.assertIn("Rua das Acácias", str(ocorrencia))

    def test_tipo_com_ocorrencia_nao_pode_ser_excluido(self):
        Ocorrencia.objects.create(
            rua="Rua das Acácias",
            data_hora=timezone.now(),
            tipo=self.tipo,
        )
        with self.assertRaises(ProtectedError):
            self.tipo.delete()
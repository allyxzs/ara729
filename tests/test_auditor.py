import json
import os
import sys
import threading
import unittest
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from auditor.cli import grafico_svg, main
from auditor.core import (DEMO_COMPOSE, DEMO_TF, auditar, auditar_compose,
                          auditar_terraform, demo_relatorio, mascarar)
from auditor.server import criar_servidor

RAIZ = os.path.join(os.path.dirname(__file__), "..")


class TestTerraform(unittest.TestCase):
    def regras(self, texto):
        return {a.regra for a in auditar_terraform(texto).achados}

    def test_demo_completa(self):
        r = demo_relatorio().resumo()
        self.assertEqual(r["recursos"], 7)
        self.assertEqual(r["total_achados"], 17)
        self.assertEqual(r["por_severidade"],
                         {"critica": 5, "alta": 5, "media": 4, "baixa": 3})
        self.assertEqual(r["pontuacao"], 0)

    def test_rede_sensivel_critica(self):
        tf = ('resource "aws_security_group" "x" { ingress { from_port = 22 '
              'cidr_blocks = ["0.0.0.0/0"] } tags = {} }')
        achados = auditar_terraform(tf).achados
        self.assertEqual(achados[0].severidade, "critica")
        self.assertEqual(achados[0].comodo, "Rede")

    def test_infra_limpa_sem_achados(self):
        tf = ('resource "aws_s3_bucket" "ok" { bucket = "ok" acl = "private" '
              'tags = { ambiente = "prod" } }')
        rel = auditar_terraform(tf)
        self.assertEqual(rel.achados, [])
        self.assertEqual(rel.pontuacao, 100)

    def test_segredo_mascarado(self):
        rel = auditar_terraform(DEMO_TF)
        evidencias = " ".join(a.evidencia for a in rel.achados)
        self.assertNotIn("senha-super-secreta-123", evidencias)
        self.assertIn("***", evidencias)
        self.assertEqual(mascarar('password = "abc123"'), 'password = "***"')

    def test_iam_curinga_e_bucket_publico(self):
        regras = self.regras(DEMO_TF)
        self.assertIn("iam-curinga", regras)
        self.assertIn("bucket-publico", regras)
        self.assertIn("banco-publico", regras)


class TestCompose(unittest.TestCase):
    def test_demo_compose(self):
        rel = auditar_compose(DEMO_COMPOSE)
        regras = {a.regra for a in rel.achados}
        self.assertEqual(rel.recursos, 2)
        for esperada in ("container-privilegiado", "socket-docker", "imagem-latest",
                         "porta-sensivel-publicada", "segredo-no-compose",
                         "sem-limite-recursos"):
            self.assertIn(esperada, regras)

    def test_compose_limpo(self):
        yml = ("services:\n  api:\n    image: minha-api:1.2.3\n"
               "    mem_limit: 512m\n    environment:\n      - SENHA=${SENHA}\n")
        self.assertEqual(auditar_compose(yml).achados, [])


class TestGeral(unittest.TestCase):
    def test_exemplos_iguais_a_demo(self):
        with open(os.path.join(RAIZ, "exemplo", "main.tf"), encoding="utf-8") as f:
            self.assertEqual(f.read(), DEMO_TF)
        with open(os.path.join(RAIZ, "exemplo", "docker-compose.yml"), encoding="utf-8") as f:
            self.assertEqual(f.read(), DEMO_COMPOSE)

    def test_auditar_detecta_formato(self):
        self.assertEqual(auditar(DEMO_COMPOSE, "x.yml").recursos, 2)
        self.assertEqual(auditar(DEMO_TF, "main.tf").recursos, 5)

    def test_grafico_deterministico(self):
        g = grafico_svg(demo_relatorio())
        self.assertEqual(g, grafico_svg(demo_relatorio()))
        self.assertIn("pontuação 0/100", g)
        self.assertIn("REDE", g)

    def test_cli_demo_e_auditar(self):
        self.assertEqual(main(["demo"]), 0)
        caminho = os.path.join(RAIZ, "exemplo", "main.tf")
        self.assertEqual(main(["auditar", caminho]), 1)  # há críticas/altas


class TestServidor(unittest.TestCase):
    def test_health_demo_e_auditar(self):
        servidor = criar_servidor(0)
        porta = servidor.server_address[1]
        fio = threading.Thread(target=servidor.serve_forever, daemon=True)
        fio.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/health") as r:
                self.assertEqual(json.load(r)["status"], "ok")
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/api/demo") as r:
                self.assertEqual(json.load(r)["total_achados"], 17)
            with urllib.request.urlopen(f"http://127.0.0.1:{porta}/") as r:
                self.assertIn("planta", r.read().decode().lower())
            pedido = urllib.request.Request(
                f"http://127.0.0.1:{porta}/api/auditar",
                data=json.dumps({"texto": DEMO_TF, "nome": "main.tf"}).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(pedido) as r:
                self.assertEqual(json.load(r)["recursos"], 5)
        finally:
            servidor.shutdown()


if __name__ == "__main__":
    unittest.main()

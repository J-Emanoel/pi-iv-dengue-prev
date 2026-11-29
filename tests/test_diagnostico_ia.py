import unittest
from unittest.mock import patch

import httpx

from backend.diagnostico_ia import registrar_erro_groq, texto_seguro


class DiagnosticoIATests(unittest.TestCase):
    def test_log_mostra_status_codigo_e_mensagem_sem_chave_url_ou_geracao(self):
        chave = "chave-ficticia-confidencial"
        banco = "postgresql://usuario:senha@host/banco"
        resposta = httpx.Response(413, headers={"x-request-id": "req_teste"}, json={"error": {
            "type": "tokens", "code": "rate_limit_exceeded", "param": None,
            "message": f"Limit 8000, Requested 12115, org_exemplo {chave} {banco}",
            "failed_generation": "nao-registrar-esta-geracao",
        }})
        with patch.dict("os.environ", {"DATABASE_URL": banco}), self.assertLogs(
            "dengueprev.assistente", level="WARNING",
        ) as captura:
            registrar_erro_groq(resposta, "openai/gpt-oss-20b", chave=chave, tentativa=1)
        log = " ".join(captura.output)
        for esperado in ("413", "rate_limit_exceeded", "12115", "8000", "req_teste", "20b"):
            self.assertIn(esperado, log)
        for proibido in (chave, banco, "org_exemplo", "nao-registrar-esta-geracao"):
            self.assertNotIn(proibido, log)

    def test_resposta_nao_json_e_metadados_malformados_nao_quebram_diagnostico(self):
        respostas = [httpx.Response(502, text="Gateway indisponível"),
                     httpx.Response(400, json={"error": {"message": "Bad request"}, "x_groq": "invalido"})]
        for resposta in respostas:
            with self.subTest(status=resposta.status_code), self.assertLogs("dengueprev.assistente"):
                registrar_erro_groq(resposta, "openai/gpt-oss-120b")

    def test_redacao_cobre_bearer_gsk_e_limita_o_tamanho(self):
        valor = texto_seguro("Bearer token_ficticio gsk_nao_expor " + "a" * 2000, limite=100)
        self.assertNotIn("token_ficticio", valor)
        self.assertNotIn("gsk_nao_expor", valor)
        self.assertLessEqual(len(valor), 100)


if __name__ == "__main__":
    unittest.main()

import copy
import json
import unittest

from backend.contexto_ia import LIMITE_HISTORICO, compactar_tabela, historico_recente, resultado_para_modelo
from backend.schemas import ConsultaAssistenteResponse, MensagemConversa


class ContextoIATests(unittest.TestCase):
    def test_tabela_preserva_todas_as_celulas_e_tipos_sem_alterar_a_origem(self):
        linhas = [dict(semana=1, municipio="Vitória", registros=0, chuva=None),
                  dict(semana=2, municipio="Vitória", registros=None, chuva=0),
                  dict(semana=3, municipio="Vitória", registros=7, chuva=2.5)]
        antes = copy.deepcopy(linhas)
        tabela = compactar_tabela(linhas)
        reconstruidas = [{**tabela["valores_constantes"], **dict(zip(tabela["colunas"], linha))}
                        for linha in tabela["linhas"]]
        self.assertEqual(reconstruidas, antes)
        self.assertEqual(linhas, antes)
        self.assertEqual(tabela["valores_constantes"], {"municipio": "Vitória"})
        self.assertEqual(compactar_tabela([{"valor": 0}, {"valor": False}])["colunas"], ["valor"])
        self.assertEqual(compactar_tabela([])["linhas"], [])

    def test_historico_anual_fica_menor_sem_perder_total_periodo_ou_observacoes(self):
        semanas = [dict(codigo_ibge="320530", nome_municipio="Vitória",
                        semana_epidemiologica=n, data_inicio=f"2024-semana-{n}",
                        registros_notificados=n, populacao=322869,
                        tipo_populacao="referencia_anual_ibge", chuva=None)
                   for n in range(1, 53)]
        resultado = dict(resumo={"total_registros_observados": sum(range(1, 53))},
                         periodo={"inicio": "2023-12-31", "fim": "2024-12-28"}, semanas=semanas)
        consulta = ConsultaAssistenteResponse(ferramenta="consultar_historico", argumentos={},
                                             sucesso=True, resultado=resultado)
        enviado = resultado_para_modelo(consulta)
        self.assertLess(len(json.dumps(enviado)), len(json.dumps(resultado)) * 0.4)
        self.assertEqual(enviado["resumo"], resultado["resumo"])
        self.assertEqual(enviado["periodo"], resultado["periodo"])
        self.assertEqual(len(enviado["semanas"]["linhas"]), 52)
        self.assertIsInstance(consulta.resultado["semanas"], list)
        self.assertEqual(consulta.resultado["semanas"], semanas)

    def test_erros_e_documentos_nao_sao_convertidos_em_tabelas(self):
        for sucesso, resultado in ((False, {"erro": "dados_indisponiveis"}),
                                   (True, {"trechos": [{"id": "R001", "trecho": "Texto oficial."}]})):
            with self.subTest(sucesso=sucesso):
                consulta = ConsultaAssistenteResponse(ferramenta="consultar_documentos", argumentos={},
                                                     sucesso=sucesso, resultado=resultado)
                self.assertEqual(resultado_para_modelo(consulta), resultado)

    def test_historico_longo_preserva_pares_recentes_dentro_do_limite(self):
        mensagens = [MensagemConversa(role="user" if i % 2 == 0 else "assistant",
                                      content=str(i) * 1000) for i in range(8)]
        resultado = historico_recente(mensagens)
        self.assertEqual(resultado, [m.model_dump() for m in mensagens[-4:]])
        self.assertLessEqual(sum(len(m["content"]) for m in resultado), LIMITE_HISTORICO)
        self.assertEqual(historico_recente([]), [])
        so_assistente = [MensagemConversa(role="assistant", content="Texto anterior.")]
        self.assertEqual(historico_recente(so_assistente), [])


if __name__ == "__main__":
    unittest.main()

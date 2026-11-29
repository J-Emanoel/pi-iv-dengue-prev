"""Representações econômicas para a LLM; os resultados completos ficam na API."""

LIMITE_HISTORICO = 4000


def historico_recente(mensagens):
    """Mantém as mensagens mais recentes sem levar toda a conversa a cada chamada."""
    recentes, tamanho = [], 0
    for mensagem in reversed(mensagens):
        if tamanho + len(mensagem.content) > LIMITE_HISTORICO:
            break
        recentes.append(mensagem)
        tamanho += len(mensagem.content)
    recentes.reverse()
    while recentes and recentes[0].role == "assistant":
        recentes.pop(0)
    return [m.model_dump() for m in recentes]


def compactar_tabela(linhas):
    """Remove chaves e valores repetidos, preservando todas as células, inclusive null e zero."""
    if not linhas:
        return {"valores_constantes": {}, "colunas": [], "linhas": []}
    campos = list(dict.fromkeys(campo for linha in linhas for campo in linha))
    constantes = {
        campo: linhas[0][campo]
        for campo in campos
        if all(campo in linha for linha in linhas)
        and all(type(linha[campo]) is type(linhas[0][campo])
                and linha[campo] == linhas[0][campo] for linha in linhas)
    }
    colunas = [campo for campo in campos if campo not in constantes]
    return {
        "valores_constantes": constantes,
        "colunas": colunas,
        "linhas": [[linha.get(campo) for campo in colunas] for linha in linhas],
    }


def resultado_para_modelo(consulta):
    """Compacta tabelas de histórico/previsões sem modificar a evidência devolvida ao frontend."""
    resultado = dict(consulta.resultado)
    if consulta.sucesso:
        for campo in ("semanas", "resultados"):
            if isinstance(resultado.get(campo), list):
                resultado[campo] = compactar_tabela(resultado[campo])
    return resultado

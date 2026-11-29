"""Diagnóstico do provedor sem registrar autenticação, prompts ou gerações rejeitadas."""

import json
import logging
import os
import re

LOGGER = logging.getLogger("dengueprev.assistente")


def texto_seguro(valor, *, segredos=(), limite=1500):
    texto = str(valor)
    for segredo in (*segredos, os.getenv("GROQ_API_KEY"), os.getenv("DATABASE_URL")):
        if segredo:
            texto = texto.replace(segredo, "[OCULTO]")
    texto = re.sub(r"(?i)Bearer\s+\S+|gsk_[A-Za-z0-9_-]+|postgres(?:ql)?(?:\+\w+)?://\S+",
                   "[CREDENCIAL_OCULTA]", texto)
    texto = re.sub(r"\borg_[A-Za-z0-9_-]+", "[ORGANIZACAO]", texto)
    return texto[:limite]


def registrar_erro_groq(resposta, modelo, *, chave="", tentativa=None):
    """Registra o status e os campos úteis do corpo; failed_generation não entra no log."""
    try:
        dados = resposta.json()
    except ValueError:
        dados = {}
        corpo = {"resposta_nao_json": resposta.text}
    else:
        erro = dados.get("error", {}) if isinstance(dados, dict) else {}
        if not isinstance(erro, dict):
            erro = {"message": erro}
        corpo = {campo: erro.get(campo) for campo in ("type", "code", "param", "message")}
    request_id = resposta.headers.get("x-request-id")
    if not request_id and isinstance(dados, dict) and isinstance(dados.get("x_groq"), dict):
        request_id = dados["x_groq"].get("id")
    corpo_seguro = {
        campo: texto_seguro(valor, segredos=(chave,)) if isinstance(valor, str)
        else valor if valor is None or isinstance(valor, (bool, int, float))
        else "[VALOR_NAO_TEXTUAL]"
        for campo, valor in corpo.items()
    }
    LOGGER.warning(
        "Groq recusou requisicao: modelo=%s status=%s tentativa=%s request_id=%s corpo=%s",
        modelo, resposta.status_code, tentativa,
        texto_seguro(request_id or "indisponivel", segredos=(chave,)),
        json.dumps(corpo_seguro, ensure_ascii=True),
    )

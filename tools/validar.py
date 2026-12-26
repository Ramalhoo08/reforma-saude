"""Valida os dados do app antes de publicar. Uso: python tools/validar.py [pasta_dos_dados]

ERROS impedem a publicação. AVISOS são uma lista de revisão: texto que pode ter ficado velho.
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

DADOS = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "data"
HOJE = datetime.now(timezone(timedelta(hours=-3))).strftime("%Y-%m-%d")  # São Paulo
DATA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATA_BR = re.compile(r"\b(\d{1,2})/(\d{1,2})/(20\d{2})\b")
STATUS = {"em vigor", "regulamentado", "em discussão"}
erros, avisos = [], []


def ler(nome):
    return json.loads((DADOS / nome).read_text(encoding="utf-8"))


def texto(o, campo, limite, onde):
    v = o.get(campo)
    if not isinstance(v, str) or not v.strip():
        erros.append(f"{onde}: campo {campo} vazio")
    elif len(v) > limite:
        erros.append(f"{onde}: {campo} com {len(v)} caracteres (máximo {limite})")


def opcao(o, campo, validos, onde):
    if o.get(campo) not in validos:
        erros.append(f"{onde}: {campo} deve ser um de {sorted(validos)}")


def data(o, campo, onde):
    if not DATA.match(str(o.get(campo, ""))):
        erros.append(f"{onde}: {campo} fora do formato AAAA-MM-DD")
        return False
    return True


def fontes(lista, onde):
    if not isinstance(lista, list) or not lista:
        erros.append(f"{onde}: precisa de ao menos uma fonte")
        return
    for f in lista:
        url = str(f.get("url", "")) if isinstance(f, dict) else ""
        if not url.startswith("https://") or "news.google.com" in url:
            erros.append(f"{onde}: fonte sem link original https -> {f}")


def lista_de_textos(o, campo, minimo, maximo, limite, onde):
    v = o.get(campo)
    if not isinstance(v, list) or not minimo <= len(v) <= maximo:
        erros.append(f"{onde}: {campo} deve ter de {minimo} a {maximo} itens")
        return
    for t in v:
        if not isinstance(t, str) or not t.strip() or len(t) > limite:
            erros.append(f"{onde}: item de {campo} vazio ou acima de {limite} caracteres -> {str(t)[:60]}")


def repetidos(valores, onde):
    vistos = set()
    for v in valores:
        if v in vistos:
            erros.append(f"{onde}: repetido -> {v}")
        vistos.add(v)


def datas_vencidas(onde, *textos):
    """O guia já ficou dizendo 'até 31/10' em dezembro: aponta datas passadas para o texto ser relido."""
    for t in textos:
        for d, m, a in DATA_BR.findall(str(t)):
            if f"{a}-{int(m):02d}-{int(d):02d}" < HOJE:
                avisos.append(f"{onde}: cita {d}/{m}/{a}, que já passou; confira se o texto não trata como futuro")


boletins, guia, painel = ler("boletins.json"), ler("dossie.json"), ler("painel.json")

# Notícias: uma edição por dia
repetidos([b.get("data") for b in boletins], "boletins.json, data")
repetidos([b.get("edicao") for b in boletins], "boletins.json, edição")
for b in boletins:
    onde = f"boletim {b.get('data')}"
    data(b, "data", onde)
    if not isinstance(b.get("edicao"), int):
        erros.append(f"{onde}: edicao deve ser número inteiro")
    curto = str(b.get("data", "")) >= "2026-12-26"  # limites de tamanho valem desde a reforma do app
    texto(b, "resumo", 600 if curto else 5000, onde)
    for n, it in enumerate(b.get("itens", []), 1):
        o = f"{onde} item {n}"
        texto(it, "titulo", 90, o)
        if str(it.get("titulo", "")).lower().startswith("fato novo"):
            erros.append(f"{o}: título não começa com 'Fato novo'; diga o fato")
        for campo, limite in (("oQueMudou", 600), ("impacto", 320), ("acao", 300)):
            texto(it, campo, limite if curto else 5000, o)
        if it.get("alcance", "saúde") not in ("saúde", "geral"):
            erros.append(f"{o}: alcance deve ser 'saúde' ou 'geral'")
        opcao(it, "status", STATUS, o)
        for campo in ("dataPublicacao", "prazo"):
            if it.get(campo):
                data(it, campo, o)
        fontes(it.get("fontes"), o)

# Guia: como está hoje, sem histórico
ids = [t.get("id") for t in guia]
repetidos(ids, "dossie.json, id")
for t in guia:
    o = f"guia {t.get('id')}"
    opcao(t, "publico", {"médicos", "geral"}, o)
    texto(t, "titulo", 60, o)
    texto(t, "resumo", 320, o)
    lista_de_textos(t, "pontos", 3, 6, 220, o)
    texto(t, "impacto", 350, o)
    texto(t, "acao", 350, o)
    opcao(t, "status", STATUS, o)
    fontes(t.get("fontes"), o)
    if data(t, "atualizadoEm", o) and t["atualizadoEm"] > HOJE:
        erros.append(f"{o}: atualizadoEm no futuro")
    datas_vencidas(o, t.get("resumo"), t.get("impacto"), t.get("acao"))

# Painel: o que é verdade hoje
if not re.match(rf"^{HOJE} \d{{2}}:\d{{2}}$", str(painel.get("verificadoEm", ""))):
    erros.append(f"painel: verificadoEm deve ser a hora desta verificação, no formato '{HOJE} HH:MM'")
s = painel.get("situacao", {})
texto(s, "titulo", 70, "painel situação")
texto(s, "texto", 280, "painel situação")
opcao(s, "status", STATUS, "painel situação")
data(s, "data", "painel situação")
fontes(s.get("fontes"), "painel situação")
if len(painel.get("numeros", [])) != 4:
    erros.append("painel: são sempre 4 números")
for n in painel.get("numeros", []):
    o = f"painel número {n.get('valor')}"
    texto(n, "valor", 12, o)
    texto(n, "rotulo", 44, o)
    texto(n, "nota", 90, o)
    fontes([n.get("fonte")], o)
    datas_vencidas(o, n.get("rotulo"), n.get("nota"))
for p in painel.get("perfis", []):
    o = f"painel perfil {p.get('id')}"
    texto(p, "nome", 34, o)
    texto(p, "hoje", 260, o)
    texto(p, "muda", 300, o)
    lista_de_textos(p, "fazer", 2, 4, 140, o)
    data(p, "atualizadoEm", o)
    for i in p.get("temas", []):
        if i not in ids:
            erros.append(f"{o}: tema inexistente no guia -> {i}")
    datas_vencidas(o, p.get("hoje"), p.get("muda"), *p.get("fazer", []))
repetidos([(p.get("data"), p.get("evento")) for p in painel.get("prazos", [])], "painel, prazos")
for p in painel.get("prazos", []):
    o = f"painel prazo {p.get('data')}"
    if data(p, "data", o) and p["data"] < HOJE:
        erros.append(f"{o}: já passou, apague -> {p.get('evento')}")
    texto(p, "evento", 90, o)
    texto(p, "detalhe", 240, o)
    opcao(p, "alcance", {"saúde", "geral", "todos"}, o)
    opcao(p, "situacao", {"confirmado", "previsto"}, o)
    fontes([p.get("fonte")], o)

if avisos:
    print("AVISOS (releia estes textos):\n- " + "\n- ".join(avisos))
if guia and not erros:
    velho = min(guia, key=lambda t: t["atualizadoEm"])
    print(f"REVISAR NESTA RODADA: tema '{velho['id']}', sem revisão desde {velho['atualizadoEm']}")
if erros:
    print("ERROS:\n- " + "\n- ".join(erros))
    sys.exit(1)
print(f"OK: {len(boletins)} boletins, {len(guia)} temas no guia, {len(painel['prazos'])} prazos")

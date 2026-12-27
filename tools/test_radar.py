"""Teste sem internet do robô de notícias. Uso: python tools/test_radar.py"""
import urllib.error
from datetime import datetime

import radar
from radar import agrupar, atos_do_comite, classificar, cortar, da_reforma, data_sp, ler_rss, limpar, links

# RSS: título, data no horário de São Paulo e resumo sem HTML nem "leia mais"
[(titulo, url, quando, resumo)] = ler_rss("""<rss><channel><item><title><![CDATA[Clínicas &amp; a CBS]]></title>
<link>https://exemplo.com.br/a</link><pubDate>Fri, 25 Dec 2026 01:30:00 +0000</pubDate>
<description><![CDATA[<p>O que <b>muda</b>, em 2027.</p> <a href="x">Leia mais</a>]]></description></item></channel></rss>""")
assert (titulo, url, quando, resumo) == ("Clínicas & a CBS", "https://exemplo.com.br/a", "2026-12-24 22:30", "O que muda, em 2027."), (titulo, quando, resumo)
assert ler_rss("<rss><item><title>P&D e IBS</title></item></rss>")[0][0] == "P&D e IBS", "& solto não pode derrubar a fonte"
assert [data_sp(t) for t in ("2026-12-24T11:40:37-03:00", "2026-12-22T15:26:31.000Z", "2026-09-11T09:19:00-0300", "23/12/2026 18h10", "ontem")] == [
    "2026-12-24 11:40", "2026-12-22 12:26", "2026-09-11 09:19", "2026-12-23 18:10", ""]
assert cortar("Uma frase inteira aqui. Outra frase que não cabe", 30) == "Uma frase inteira aqui."
assert limpar("Texto. O post Texto apareceu primeiro em Site.") == "Texto."
assert links('<a href="/n/2026/a">Notícia com título bem comprido</a><a href="/sobre">Página sobre o nosso site</a>', "https://x.br/", r"/n/20\d\d/.") == {
    "https://x.br/n/2026/a": "Notícia com título bem comprido"}

# Assunto: entra o que é da reforma, não o que só parece
assert da_reforma("Split payment começa em 2027") and da_reforma("Governo muda tributação de lucros e dividendos")
assert not da_reforma("Rede de TV CBS News demite apresentador") and not da_reforma("Petroleira paga dividendos recordes")
assert not da_reforma("Comitê Gestor do IBS elege nova diretoria"), "o nome do órgão sozinho não é assunto"


def noticia(veiculo, titulo, tipo="imprensa", quando="2026-12-26 09:00", resumo=""):
    return classificar(veiculo, tipo, titulo, "https://exemplo.com.br/" + titulo, quando, resumo)


# Médicos ou geral, e o tema do guia
n = noticia("G1", "Planos de saúde: como fica o IBS")
assert n["saude"] and n["tema"] == "convenios-operadoras", n
assert not noticia("G1", "A saúde financeira das empresas e o IBS")["saude"]
assert not noticia("G1", "Hospitalidade e turismo pedem alíquota menor de IBS")["saude"]
n = noticia("Contábeis", "CNPJ técnico passa a valer em março")
assert n["saude"] and n["tema"] == "medico-autonomo", "vale para o médico mesmo sem citar médicos"
assert noticia("APM", "Guia da reforma tributária")["saude"], "entidade médica vai sempre para a área dos médicos"

# A mesma notícia em vários veículos vira uma só, da fonte oficial; atos com títulos parecidos continuam separados
grupos = agrupar([
    noticia("Folha", "Receita e Comitê Gestor confirmam adiamento da CBS para março"),
    noticia("Receita Federal", "Receita e Comitê Gestor confirmam adiamento para março de 2027", "oficial"),
    noticia("Comitê Gestor do IBS", "Ato Conjunto RFB/CGIBS nº 26, de 22 de dezembro de 2026", "oficial"),
    noticia("Comitê Gestor do IBS", "Ato Conjunto RFB/CGIBS nº 27, de 22 de dezembro de 2026", "oficial"),
])
assert len(grupos) == 3, [g["titulo"] for g in grupos]
assert [(g["veiculo"], [t["veiculo"] for t in g["tambem"]]) for g in grupos if g["tambem"]] == [("Receita Federal", ["Folha"])], grupos

# Atos do Comitê Gestor: quadro partido em três, ementa que não cita IBS nem CBS e resolução interna, que não entra
atos = atos_do_comite("""<h4 class="panel-title">ATO CONJUNTO RFB/CGIBS Nº 26, DE 22 DE DEZEMBRO DE 2026</h4><div></div>
<h4 class="panel-title"></h4><a href="/upload/ato26.pdf">Ato 26 <small>(.pdf 382,30 KBytes)</small></a>
<h4 class="panel-title">Dispõe sobre a suspensão da CBS.</h4><p>Publicado e disponibilizado no site do CGIBS em 23/12/2026</p>
<h4 class="panel-title">ATO CONJUNTO RFB/CGIBS Nº 27, DE 22 DE DEZEMBRO DE 2026</h4><a href="/upload/ato27.pdf">Ato 27 <small>(.pdf 1,2 MBytes)</small></a>
<p>Altera as datas de emissão dos documentos fiscais eletrônicos.</p><p>Publicado no site do CGIBS em 23/12/2026</p>
<h4 class="panel-title">RESOLUÇÃO CGIBS Nº 24, DE 02 DE DEZEMBRO DE 2026</h4><a href="/upload/res24.pdf">Res <small>(.pdf 5,1 KBytes)</small></a>
<p>Dispõe sobre as licitações do Comitê Gestor do Imposto sobre Bens e Serviços.</p><p>Publicada no site do CGIBS em 02/12/2026</p>""", "https://www.cgibs.gov.br/")
assert atos == [
    ("Ato Conjunto RFB/CGIBS nº 26, de 22 de dezembro de 2026", "https://www.cgibs.gov.br/upload/ato26.pdf", "2026-12-23 00:00", "Dispõe sobre a suspensão da CBS."),
    ("Ato Conjunto RFB/CGIBS nº 27, de 22 de dezembro de 2026", "https://www.cgibs.gov.br/upload/ato27.pdf", "2026-12-23 00:00", "Altera as datas de emissão dos documentos fiscais eletrônicos."),
], atos


# Virada do ano: a página de janeiro ainda não existe e uma notícia de dezembro está fora do ar; a fonte continua valendo
def internet_falsa(url):
    if "/2027/janeiro" in url or url.endswith("/quebrada"):
        raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
    if url.endswith("/2026/dezembro"):
        return '<a href="/n/2026/dezembro/boa">Receita explica a cobrança da CBS</a><a href="/n/2026/dezembro/quebrada">Receita explica a cobrança do IBS</a>'
    return '<meta property="og:title" content="Receita explica a cobrança da CBS"><meta property="article:published_time" content="2026-12-30T10:00:00-03:00">'


def falha(fonte, dia):
    try:
        radar.coletar(fonte, set(), dia)
    except Exception as e:
        return str(e)


radar.baixar = internet_falsa
receita = ("Receita Federal", "oficial", "https://x.br/n/{ano}/{mes}", r"/n/{ano}/{mes}/.", False)
assert [(n["titulo"], n["quando"]) for n in radar.coletar(receita, set(), datetime(2027, 1, 2))] == [("Receita explica a cobrança da CBS", "2026-12-30 10:00")]
assert "404" in falha(receita, datetime(2027, 1, 20)), "depois do dia 10, página do mês inexistente é falha"
radar.baixar = lambda url: "<rss><channel></channel></rss>"
assert falha(("InfoMoney", "imprensa", "https://x.br/feed"), datetime(2027, 1, 2)) == "o canal veio vazio", "fonte vazia precisa aparecer como falha"
print("OK: robô de notícias")

"""Robô de notícias da reforma tributária: sem IA, roda no GitHub Actions todos os dias e alimenta o app.

Uso: python tools/radar.py PASTA_DE_SAIDA [acervo_anterior.json]
Lê canais RSS e páginas de órgãos públicos, guarda só o que fala da reforma, separa médicos e geral,
junta a mesma notícia publicada por vários veículos e grava noticias.json (app) e acervo.json (memória do robô).

Antes de incluir uma fonte, confira o robots.txt dela. Ficaram de fora por isso: Diário Oficial (os atos vêm do site
do Comitê Gestor), Jornal Contábil e a busca da CNN. O STF recusa robôs: as decisões chegam pela Agência Brasil.
Contadores.cnt.br, Futuro da Saúde e Saúde Business recusam os servidores do GitHub.
"""
import gzip
import html
import json
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

SP = timezone(timedelta(hours=-3))  # São Paulo não tem horário de verão desde 2019
UA = {"User-Agent": "Mozilla/5.0 (compatible; LeitorDeNoticias/1.0)"}  # nome genérico: nada que identifique o escritório
INICIO = "2026-12-21"  # antes disso o app só tem as edições revisadas de data/boletins.json
DIAS = 90
MESES = ["janeiro", "fevereiro", "marco", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]
BUSCA = "?s=reforma+tribut%C3%A1ria&feed=rss2"  # sites em WordPress devolvem a busca como RSS

# (veículo, tipo, endereço do RSS)
RSS = [
    ("Agência Senado", "oficial", "https://www12.senado.leg.br/noticias/feed/todasnoticias/RSS"),
    ("Agência Câmara", "oficial", "https://www.camara.leg.br/noticias/rss/ultimas-noticias"),
    ("Agência Câmara", "oficial", "https://www.camara.leg.br/noticias/rss/dinamico/ECONOMIA"),
    ("Agência Brasil", "imprensa", "https://agenciabrasil.ebc.com.br/rss/economia/feed.xml"),
    ("Agência Brasil", "imprensa", "https://agenciabrasil.ebc.com.br/rss/justica/feed.xml"),
    ("Agência Brasil", "imprensa", "https://agenciabrasil.ebc.com.br/rss/politica/feed.xml"),
    ("Agência Brasil", "imprensa", "https://agenciabrasil.ebc.com.br/rss/saude/feed.xml"),
    ("G1", "imprensa", "https://g1.globo.com/rss/g1/economia/"),
    ("O Globo", "imprensa", "https://pox.globo.com/rss/oglobo/economia"),
    ("Valor Econômico", "imprensa", "https://pox.globo.com/rss/valor"),
    ("Folha de S.Paulo", "imprensa", "https://feeds.folha.uol.com.br/mercado/rss091.xml"),
    ("Estadão", "imprensa", "https://www.estadao.com.br/arc/outboundfeeds/feeds/rss/sections/economia/"),
    ("CNN Brasil", "imprensa", "https://www.cnnbrasil.com.br/feed/"),
    ("InfoMoney", "imprensa", "https://www.infomoney.com.br/tudo-sobre/reforma-tributaria/feed/"),
    ("Exame", "imprensa", "https://exame.com/feed/"),
    ("Veja", "imprensa", "https://veja.abril.com.br/noticias-sobre/reforma-tributaria/feed/"),
    ("Poder360", "imprensa", "https://www.poder360.com.br/feed/"),
    ("Poder360", "imprensa", "https://www.poder360.com.br/tag/reforma-tributaria/feed/"),
    ("Gazeta do Povo", "imprensa", "https://www.gazetadopovo.com.br/feed/rss/economia.xml"),
    ("Correio Braziliense", "imprensa", "https://www.correiobraziliense.com.br/rss/noticia/economia/rss.xml"),
    ("JOTA", "imprensa", "https://www.jota.info/feed"),
    ("Conjur", "imprensa", "https://www.conjur.com.br/feed/"),
    ("Conjur", "imprensa", "https://www.conjur.com.br/tag/reforma-tributaria/feed/"),
    ("Contábeis", "imprensa", "https://www.contabeis.com.br/rss/noticias/"),
    ("Portal Contábil SC", "imprensa", "https://portalcontabilsc.com.br/feed/"),
    ("IOB Notícias", "imprensa", "https://noticias.iob.com.br/feed/"),
    ("Guia Tributário", "imprensa", "https://guiatributario.net/feed/"),
    ("Portal da Reforma Tributária", "imprensa", "https://www.reformatributaria.com/" + BUSCA),
    ("MundoCoop", "imprensa", "https://mundocoop.com.br/" + BUSCA),
    ("Fenacon", "entidade", "https://fenacon.org.br/" + BUSCA),
    ("CFC", "entidade", "https://cfc.org.br/" + BUSCA),
    ("Agência Sebrae", "entidade", "https://agenciasebrae.com.br/feed/"),
]
# Veículos da saúde: o que publicam sobre a reforma vai sempre para a área dos médicos
RSS_SAUDE = [
    ("Medicina S/A", "imprensa", "https://medicinasa.com.br/" + BUSCA),
    ("Saúde Debate", "imprensa", "https://saudedebate.com.br/" + BUSCA),
    ("Setor Saúde", "imprensa", "https://setorsaude.com.br/feed/"),
    ("Panorama Farmacêutico", "imprensa", "https://panoramafarmaceutico.com.br/feed/"),
    ("CFM", "entidade", "https://portal.cfm.org.br/" + BUSCA),
    ("CFO", "entidade", "https://website.cfo.org.br/" + BUSCA),
    ("CFP", "entidade", "https://site.cfp.org.br/" + BUSCA),
    ("AMB", "entidade", "https://amb.org.br/" + BUSCA),
    ("APM", "entidade", "https://www.apm.org.br/" + BUSCA),
    ("Anahp", "entidade", "https://www.anahp.com.br/" + BUSCA),
    ("FBH", "entidade", "https://fbh.com.br/" + BUSCA),
    ("CMB (Santas Casas)", "entidade", "https://www.cmb.org.br/feed/"),
    ("SindHosp", "entidade", "https://sindhosp.org.br/" + BUSCA),
    ("FEHOESP", "entidade", "https://fehoesp360.org.br/" + BUSCA),
    ("Sinmed-MG", "entidade", "https://sinmedmg.org.br/" + BUSCA),
    ("Anadem", "entidade", "https://anadem.org.br/" + BUSCA),
    ("Abramed", "entidade", "https://abramed.org.br/" + BUSCA),
    ("Abramge", "entidade", "https://abramge.com.br/" + BUSCA),
    ("Abimo", "entidade", "https://abimo.org.br/" + BUSCA),
]
# (veículo, tipo, página com a lista de notícias, padrão do endereço de uma notícia, tudo ali é da reforma?)
PAGINAS = [
    ("Receita Federal", "oficial", "https://www.gov.br/receitafederal/pt-br/assuntos/noticias/{ano}/{mes}", r"/noticias/{ano}/{mes}/.", False),
    ("Ministério da Fazenda", "oficial", "https://www.gov.br/fazenda/pt-br/assuntos/noticias", r"/noticias/20\d\d/.", False),
    ("Comitê Gestor do IBS", "oficial", "https://www.cgibs.gov.br/", r"cgibs\.gov\.br/.", False),
    ("NFS-e Nacional", "oficial", "https://www.gov.br/nfse/pt-br", r"/nfse/pt-br/noticias/.", True),
    ("Simples Nacional", "oficial", "https://www8.receita.fazenda.gov.br/SimplesNacional/", r"NoticiaCompleta\.aspx", True),
    ("ANS", "oficial", "https://www.gov.br/ans/pt-br/assuntos/noticias", r"/ans/pt-br/assuntos/noticias/.", False),
    ("Migalhas", "imprensa", "https://www.migalhas.com.br/quentes", r"/quentes/\d+/.", False),
]
ATOS = [("Comitê Gestor do IBS", "atos", "https://www.cgibs.gov.br/" + p) for p in ("atos-conjuntos", "resolucoes", "portarias-conjuntas")]

ASSUNTO = re.compile(
    r"reforma tribut|\bibs\b|\bcbs\b|imposto seletivo|simples nacional|nfs-?e\b|split payment|\bdere\b|lucro presumido|cnpj t[ée]cnico|"
    r"imposto sobre bens e servi|contribui[çc][ãa]o (social )?sobre bens e servi|"
    r"(tribut|impost|reten[çc])[^.]{0,60}\bdividendos|dividendos\b[^.]{0,60}(tribut|impost|reten[çc])|\bir m[ií]nimo|imposto (de renda )?m[ií]nimo", re.I)
COMITE = re.compile(r"comit[êe] gestor d[oa] (ibs|imposto sobre bens e servi[çc]os)", re.I)  # o nome do órgão, sozinho, não é assunto
FORA = re.compile(r"cbs news|emissora|\bnbc\b|\btrump\b", re.I)  # CBS também é um canal de TV dos Estados Unidos
SAUDE = re.compile(
    r"\bm[ée]dic[oa]s?\b|medicina|cl[íi]nicas?\b|consult[óo]rio|hospita(l|is|lar(es)?)\b|laborat[óo]rios?\b|farm[áa]c|medicament|filantr|santas? casas?|odonto|dentista|"
    r"enferm|fisioterap|psic[óo]log|unimed|planos? de sa[úu]de|sa[úu]de(?! (financeira|fiscal|das empresas|do caixa|das contas))", re.I)
# Tema do guia (data/dossie.json) a que a notícia se liga; vale o primeiro que casar. Os marcados com True só valem para notícia de saúde.
TEMAS = [(i, re.compile(p, re.I), so_saude) for i, p, so_saude in [
    ("cooperativas-medicas", r"cooperativ", True),
    ("filantropicas", r"filantr|santas? casas?|\bcebas\b|imun(e|idade)", True),
    ("convenios-operadoras", r"planos? de sa[úu]de|operadora|conv[êe]nio|glosa|\bdere\b", True),
    ("compras-saude", r"medicament|rem[ée]dio|dispositivo|equipamento|farm[áa]c", True),
    ("medico-autonomo", r"cnpj t[ée]cnico|nanoempreendedor|profissiona(l|is) (libera|aut[ôo]nom)|m[ée]dicos? aut[ôo]nom", False),
    ("iss-sociedades-medicas", r"iss fixo|uniprofission|sociedades? (de )?profissiona", False),
    ("dividendos-ir-minimo", r"dividendo|\bir m[ií]nimo|imposto (de renda )?m[ií]nimo|altas rendas", False),
    ("lucro-presumido", r"lucro presumido", False),
    ("imposto-seletivo", r"imposto seletivo", False),
    ("creditos-split-payment", r"split payment|cr[ée]ditos? (de|do|da|presumido)|creditamento", False),
    ("notas-fiscais", r"nfs-?e\b|nf-?e\b|notas? fisca|danfe|emissor nacional|documentos? fisca", False),
    ("simples-nacional", r"simples nacional|\bmeis?\b|pgdas|microempre|pequenas empresas", False),
    ("conformidade", r"conformidade|ambiente beta|penalidade|autorregulariza", False),
    ("aliquota-cbs-2027", r"al[íi]quotas? (de refer|padr|d[ao] (cbs|ibs))|\bcbs (de|em) \d", False),
    ("reducao-60-saude", r"redu[çc][ãa]o de 60|servi[çc]os de sa[úu]de", True),
    ("calendario", r"adia|cronograma|calend[áa]rio|1[ºo°]? de mar[çc]o|mar[çc]o de 2027|toffoli", False),
]]
TEMAS_DE_MEDICO = {"medico-autonomo", "iss-sociedades-medicas", "dividendos-ir-minimo"}  # valem para o médico mesmo quando a notícia não o cita
SIGLAS = {s.lower(): s for s in "RFB CGIBS CGSN PGFN MF SUARA COTEPE CNPJ IBS CBS ICMS ISS IPI IRPF IRPJ CSLL PIS IN AGU STF CGU CVM ANS".split()}
PESO = {"oficial": 0, "imprensa": 1, "entidade": 2}


def baixar(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
        corpo, charset = r.read(4_000_000), r.headers.get_content_charset()
    if corpo[:2] == b"\x1f\x8b":  # o G1 manda compactado mesmo sem pedir
        corpo = gzip.decompress(corpo)
    declarado = re.search(rb"""(?:encoding|charset)=["']?([\w-]+)""", corpo[:1024])
    return corpo.decode(charset or (declarado[1].decode() if declarado else "utf-8"), "replace")


def da_reforma(texto):
    return bool(ASSUNTO.search(COMITE.sub("", texto))) and not FORA.search(texto)


def limpar(texto):
    t = re.sub(r"<[^>]+>", " ", html.unescape(html.unescape(texto or "")))
    t = re.split(r"\b(?:The post|O post|O conte[úu]do) .{0,200}?(?:appeared first|apareceu primeiro|foi publicado primeiro)|Leia (?:mais|tamb[ée]m)\b|Continue lendo|\[&hellip;\]|\[…\]", t)[0]
    return re.sub(r" ([,.;:!?)])", r"\1", re.sub(r"\s+", " ", t)).strip()


def cortar(texto, limite):
    """Corta no fim de uma frase; se não houver, no fim de uma palavra."""
    if len(texto) <= limite:
        return texto
    pedaco = texto[:limite]
    fim = max(pedaco.rfind(". "), pedaco.rfind("! "), pedaco.rfind("? "))
    return pedaco[:fim + 1] if fim > limite * 0.4 else pedaco[:pedaco.rfind(" ")].rstrip(",;:") + "…"


def data_sp(texto):
    """Data de RSS, ISO ou dd/mm/aaaa no horário de São Paulo; vazio se não reconhecer."""
    t = (texto or "").strip()
    try:
        d = datetime.fromisoformat(re.sub(r"([+-]\d\d)(\d\d)$", r"\1:\2", t.replace("Z", "+00:00")))
    except ValueError:
        try:
            d = parsedate_to_datetime(t)
        except (TypeError, ValueError):
            m = re.match(r"(\d\d)/(\d\d)/(\d{4})(?:\D+(\d\d)[h:](\d\d))?", t)
            if not m:
                return ""
            d = datetime(int(m[3]), int(m[2]), int(m[1]), int(m[4] or 0), int(m[5] or 0))
    return (d.astimezone(SP) if d.tzinfo else d).strftime("%Y-%m-%d %H:%M")


def ler_rss(xml):
    """[(título, endereço, data, resumo)] de RSS, RDF ou Atom."""
    try:
        raiz = ET.fromstring(xml)
    except ET.ParseError:  # há sites que mandam & solto ou caractere de controle
        raiz = ET.fromstring(re.sub(r"&(?!#?\w+;)", "&amp;", re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", xml)))
    nome = lambda e: e.tag.split("}")[-1]
    itens = []
    for it in raiz.iter():
        if nome(it) not in ("item", "entry"):
            continue
        campos = {}
        for c in it:
            valor = (c.text or "").strip() or (c.get("href", "") if nome(c) == "link" else "")
            if valor:
                campos.setdefault(nome(c), valor)
        itens.append((limpar(campos.get("title")), campos.get("link", ""),
                      data_sp(campos.get("pubDate") or campos.get("published") or campos.get("date") or campos.get("updated")),
                      limpar(campos.get("description") or campos.get("summary"))))
    return itens


def links(pagina, base, padrao):
    """{endereço: texto} dos links que parecem notícia."""
    achados = {}
    for href, miolo in re.findall(r'<a\b[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', pagina, re.S | re.I):
        url, texto = urllib.parse.urljoin(base, html.unescape(href)), limpar(miolo)
        if len(texto) >= 25 and re.search(padrao, url):
            achados.setdefault(url, texto)
    return achados


def ficha(url):
    """Título, data e resumo que a própria página declara."""
    t = baixar(url)

    def meta(*nomes):
        for n in nomes:
            for a, b in re.findall(rf'<meta[^>]+(?:property|name)="{n}"[^>]+content="([^"]*)"|<meta[^>]+content="([^"]*)"[^>]+(?:property|name)="{n}"', t, re.I):
                if limpar(a or b):
                    return limpar(a or b)
        return ""

    data = meta("article:published_time", "DC.date.created") or next(iter(re.findall(r'"datePublished"\s*:\s*"([^"]+)"', t)), "")
    if not data:
        data = next(iter(re.findall(r"\d\d/\d\d/\d{4}(?: ?\D{0,4}\d\d[h:]\d\d)?", re.sub(r"<[^>]+>", " ", t))), "")
    paragrafos = map(limpar, re.findall(r"<p\b[^>]*>(.*?)</p>", t, re.S))
    return meta("og:title"), data_sp(data), meta("og:description", "description") or next((p for p in paragrafos if len(p) > 80), "")


def titulo_de_ato(t):
    """'ATO CONJUNTO RFB/CGIBS Nº 27, DE 22 DE DEZEMBRO' -> 'Ato Conjunto RFB/CGIBS nº 27, de 22 de dezembro'."""
    t = re.sub(r"[^\W\d_]+", lambda m: SIGLAS.get(m[0].lower(), m[0].lower()), t)
    return re.sub(r"^(.*?)(?=\bnº|,|$)", lambda m: re.sub(r"\b(?!de\b|do\b|da\b|e\b)[a-zà-ú]", lambda x: x[0].upper(), m[1]), t, count=1)


def atos_do_comite(pagina, base):
    """[(título, PDF, data, ementa)] dos atos publicados no site do Comitê Gestor."""
    atos = []
    for quadro in re.split(r'<h4 class="panel-title">', pagina)[1:]:
        if re.match(r"(?i)(ato|resolu|portaria)", limpar(quadro.split("</h4>")[0])):
            atos.append(quadro)
        elif atos:  # às vezes o título, o PDF e a ementa vêm em quadros separados
            atos[-1] += quadro
    if not atos:
        raise ValueError("a página veio sem atos")
    saida = []
    for ato in atos:
        titulo, _, corpo = ato.partition("</h4>")
        texto, pdf = limpar(corpo), re.search(r'href="([^"]*/upload/[^"]+)"', corpo)
        data = re.search(r"Publicad.{0,90}?em (\d\d/\d\d/\d{4})", texto)
        ementa = re.search(r"(?:KBytes|MBytes)\)\s*(.*?)\s*Publicad", texto)
        # atos e portarias conjuntas com a Receita são sempre da reforma; resolução pode ser assunto interno do Comitê
        if pdf and data and ementa and (not re.match(r"(?i)resolu", limpar(titulo)) or da_reforma(ementa[1])):
            saida.append((titulo_de_ato(limpar(titulo)), urllib.parse.urljoin(base, pdf[1]), data_sp(data[1]), ementa[1]))
    return saida


def classificar(veiculo, tipo, titulo, url, quando, resumo):
    comeco = f"{titulo}. {resumo[:260]}"
    saude = veiculo in {f[0] for f in RSS_SAUDE} or bool(SAUDE.search(comeco))
    tema = next((i for texto in (titulo, comeco) for i, p, so_saude in TEMAS if (saude or not so_saude) and p.search(texto)), "")
    return {"titulo": titulo, "url": url, "quando": quando, "veiculo": veiculo, "tipo": tipo, "saude": saude or tema in TEMAS_DE_MEDICO, "tema": tema,
            "resumo": cortar(resumo, 600 if tipo == "oficial" else 300)}


def coletar(fonte, vistos, agora):
    """Lê uma fonte e devolve só o que é da reforma, já com data e resumo."""
    veiculo, tipo, url, *resto = fonte
    if tipo == "atos":
        brutos, sempre, tipo = atos_do_comite(baixar(url), url), True, "oficial"
    elif resto:  # página com lista de notícias: abre as novas para pegar data e resumo
        padrao, sempre = resto
        meses = [agora] + ([agora.replace(day=1) - timedelta(days=1)] if agora.day <= 10 and "{mes}" in url else [])
        achados, brutos, erro = {}, [], None
        for m in meses:
            troca = lambda s: s.replace("{ano}", str(m.year)).replace("{mes}", MESES[m.month - 1])
            try:
                achados.update(list(links(baixar(troca(url)), troca(url), troca(padrao)).items())[:40])
            except urllib.error.HTTPError as e:
                if e.code != 404 or len(meses) == 1:  # a página do mês só nasce com a primeira notícia
                    raise
        if not achados:
            raise ValueError("a página veio sem notícias")
        for u, texto in achados.items():
            if u in vistos or not (sempre or da_reforma(texto)):
                continue
            try:
                titulo, quando, resumo = ficha(u)
            except Exception as e:  # uma notícia fora do ar não derruba a fonte: tenta de novo na próxima leitura
                erro = e
                continue
            texto = re.sub(r"^\d\d/\d\d/\d{4}\s*", "", texto)
            brutos.append((re.sub(r"\s+[-–|]\s+(Migalhas|Receita Federal|Minist[ée]rio.*)$", "", titulo) or texto, u, quando, resumo))
        if erro and not brutos:
            raise erro
    else:
        sempre = False
        brutos = ler_rss(baixar(url))
        if not brutos:
            raise ValueError("o canal veio vazio")
    saida = []
    for titulo, u, quando, resumo in brutos:
        if not titulo or not u.startswith("https://") or u in vistos or quando[:10] < INICIO:
            continue
        if not (sempre or da_reforma(f"{titulo}. {resumo[:260]}")):
            continue
        if not resumo:
            try:
                resumo = ficha(u)[2]
            except Exception:  # sem resumo a notícia ainda vale pelo título e pelo link
                pass
        saida.append(classificar(veiculo, tipo, titulo, u, min(quando, agora.strftime("%Y-%m-%d %H:%M")), resumo))
    return saida


def palavras(titulo):
    t = unicodedata.normalize("NFD", titulo.lower()).encode("ascii", "ignore").decode()
    return {p[:7] for p in re.findall(r"[a-z]{4,}|\d+", t)} - {"para", "pela", "pelo", "sobre", "como", "mais", "reforma", "tributa", "entenda", "saiba"}


def agrupar(acervo):
    """A mesma notícia em vários veículos vira uma, da fonte de maior peso, com a lista das demais."""
    grupos = []
    for n in sorted(acervo, key=lambda n: (PESO[n["tipo"]], n["quando"])):
        p, dia = palavras(n["titulo"]), datetime.fromisoformat(n["quando"])
        for g in grupos:
            comum = len(p & g["p"])
            mesmo = n["titulo"].lower() == g["n"]["titulo"].lower()
            # dois textos do mesmo veículo são notícias diferentes: atos numerados têm títulos quase iguais
            if mesmo or (n["veiculo"] != g["n"]["veiculo"] and comum >= 3 and comum / min(len(p), len(g["p"])) >= 0.6 and abs((dia - g["dia"]).days) <= 3):
                if n["veiculo"] not in [g["n"]["veiculo"]] + [t["veiculo"] for t in g["n"]["tambem"]]:
                    g["n"]["tambem"].append({"veiculo": n["veiculo"], "url": n["url"]})
                g["n"]["saude"] = g["n"]["saude"] or n["saude"]
                break
        else:
            grupos.append({"p": p, "dia": dia, "n": {**n, "tambem": []}})
    return sorted((g["n"] for g in grupos), key=lambda n: n["quando"], reverse=True)


def main(saida, anterior=None):
    agora, saida = datetime.now(SP).replace(tzinfo=None), Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    acervo = json.loads(Path(anterior).read_text(encoding="utf-8")) if anterior and Path(anterior).exists() else []
    vistos = {n["url"] for n in acervo}
    fontes = RSS + RSS_SAUDE + PAGINAS + ATOS
    falhas = {}

    def tentar(fonte):
        try:
            return coletar(fonte, vistos, agora)
        except Exception as e:  # uma fonte fora do ar não pode derrubar o robô
            falhas[fonte[0]] = str(e)[:120]
            return []

    with ThreadPoolExecutor(12) as ex:
        for novas in ex.map(tentar, fontes):
            acervo += [n for n in novas if n["url"] not in vistos and not vistos.add(n["url"])]
    corte = (agora - timedelta(days=DIAS)).strftime("%Y-%m-%d")
    acervo = [n for n in acervo if n["quando"][:10] >= corte]
    nomes = sorted({f[0] for f in fontes})
    app = {"geradoEm": agora.strftime("%Y-%m-%d %H:%M"), "fontes": nomes, "falharam": sorted(falhas), "itens": agrupar(acervo)}
    (saida / "acervo.json").write_text(json.dumps(acervo, ensure_ascii=False, indent=0), encoding="utf-8")
    (saida / "falhas.json").write_text(json.dumps(falhas, ensure_ascii=False, indent=0), encoding="utf-8")  # motivo de cada fonte sem resposta
    (saida / "noticias.json").write_text(json.dumps(app, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{app['geradoEm']}: {len(acervo)} notícias em {len(app['itens'])} assuntos; {len(nomes) - len(falhas)} de {len(nomes)} fontes responderam")
    for nome, erro in sorted(falhas.items()):
        print(f"  sem resposta: {nome}: {erro}")
    if len(falhas) > len(nomes) / 2:
        sys.exit("mais da metade das fontes falhou: nada será publicado")


if __name__ == "__main__":
    main(*sys.argv[1:3])

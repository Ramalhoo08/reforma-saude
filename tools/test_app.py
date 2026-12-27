# Testa o app no Edge em modo iPhone: atualizar sem recarregar, puxar com o dedo, transições, telas enxutas e a aba Circular.
# Uso: pip install playwright; python tools/test_app.py (usa o Edge instalado e notícias inventadas, sem internet do robô)
import asyncio, datetime, functools, http.server, json, threading
from pathlib import Path
from playwright.async_api import async_playwright

class Mudo(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Mudo, directory=str(Path(__file__).resolve().parent.parent)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}/index.html'
IPHONE = dict(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True, locale='pt-BR', timezone_id='America/Sao_Paulo')
AGORA = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
def robo(n):
    return {'geradoEm': f'{AGORA:%Y-%m-%d} 00:{n:02}', 'fontes': ['A', 'B'], 'falharam': [], 'itens': [{'titulo': f'Notícia de teste {i}', 'url': f'https://exemplo.com.br/{i}', 'quando': f'{AGORA:%Y-%m-%d} 00:{i:02}',
            'veiculo': 'Teste', 'tipo': 'imprensa', 'saude': i % 2 == 0, 'tema': '', 'resumo': 'Resumo de teste. ' * 6, 'tambem': []} for i in range(n)]}
falhas = []
def confere(nome, ok, extra=''):
    print('ok   ' if ok else 'FALHA', nome, extra); ok or falhas.append(nome)

class App:
    async def abre(self, nav, rota, **op):
        self.robo, self.versao, self.offline, self.erros = robo(10), None, False, []
        ctx = await nav.new_context(**IPHONE, **op); self.p = p = await ctx.new_page(); p.on('pageerror', lambda e: self.erros.append(str(e)))
        async def noticias(r): await (r.abort() if self.offline else r.fulfill(headers={'access-control-allow-origin': '*'}, body=json.dumps(self.robo)))
        async def pagina(r): await (r.continue_() if r.request.method != 'HEAD' or not (self.offline or self.versao) else r.abort() if self.offline else r.fulfill(headers={'last-modified': self.versao}))
        await ctx.route('**/radar/noticias.json', noticias); await ctx.route('**/index.html*', pagina)
        await p.goto(BASE + rota); await p.wait_for_selector('.card, .escolha, .prazo'); await p.wait_for_timeout(600); await p.evaluate('window.mesma = 1')
        self.cdp = await ctx.new_cdp_session(p); return p
    async def dedo(self, tipo, *ys): await self.cdp.send('Input.dispatchTouchEvent', {'type': tipo, 'touchPoints': [{'x': 195, 'y': y} for y in ys]})
    async def puxa(self, ate):
        await self.dedo('touchStart', 300); vaos = []
        for y in range(312, ate + 1, 12): await self.dedo('touchMove', y); vaos.append(await self.p.evaluate('vao.x'))
        return vaos
    async def aviso(self): return await self.p.inner_text('#aviso')

async def puxar(nav):
    a = App(); p = await a.abre(nav, '#inicio')
    confere('Nada deixa o iPhone pôr névoa no alto do app', await p.evaluate("!document.querySelector('[content=black-translucent]') && getComputedStyle(document.body).backgroundColor === getComputedStyle(cabecalho).backgroundColor && !!document.elementFromPoint(195, 4).closest('.topo')"))
    v = await a.puxa(384); confere('A tela acompanha o dedo', v == sorted(v) and 20 < v[-1] < 64, f'{v[-1]:.0f} px')
    await a.dedo('touchEnd'); await p.wait_for_timeout(700); confere('Puxão curto só volta', await p.evaluate('vao.x === 0 && !ocupado'))
    v = await a.puxa(480); await a.dedo('touchEnd'); confere('Puxão longo atualiza', v[-1] > 64 and await p.evaluate('ocupado'))
    await p.wait_for_timeout(1500); confere('Fecha e avisa, sem recarregar a página', await p.evaluate('vao.x === 0 && window.mesma === 1') and 'Nenhuma notícia nova' in await a.aviso(), await a.aviso())
    await a.puxa(480); await a.dedo('touchCancel'); confere('Gesto interrompido pelo sistema não atualiza', not await p.evaluate('ocupado') and not a.erros, str(a.erros))

async def dedo_na_tela(nav):
    a = App(); p = await a.abre(nav, '#medicos/novidades'); total = await p.evaluate('dados.noticias.length'); primeira = "document.querySelector('#lista h3:not(.dia)').textContent"; antes = await p.evaluate(primeira)
    await a.dedo('touchStart', 420); await a.dedo('touchMove', 440); await a.dedo('touchMove', 500); a.robo = robo(16); await p.evaluate('atualizar()')
    confere('Notícia que chega durante o puxão não troca a tela debaixo do dedo', await p.evaluate('dados.noticias.length') == total + 6 and await p.evaluate(primeira) == antes and await p.evaluate('vao.x') > 0)
    await a.dedo('touchEnd'); await p.wait_for_timeout(1200); confere('Ao soltar, a tela volta e a notícia aparece', await p.evaluate('vao.x === 0 && !puxando') and await p.evaluate(primeira) != antes and not a.erros, f"vão {await p.evaluate('vao.x'):.0f} {a.erros}")

async def atualizar(nav):
    a = App(); p = await a.abre(nav, '#medicos/novidades'); c = p.locator('#lista .card').nth(5); await c.locator('summary').click(); await p.wait_for_timeout(450)
    texto = await c.locator('h3').inner_text(); y0 = await c.evaluate('d => (scrollBy(0, d.getBoundingClientRect().top - 150), d.getBoundingClientRect().top)'); total = await p.evaluate('dados.noticias.length')
    a.robo = robo(16); await p.evaluate('atualizar()'); c = p.locator('#lista .card', has=p.get_by_role('heading', name=texto, exact=True)).first; y1 = await c.evaluate('d => d.getBoundingClientRect().top')
    confere('Notícia nova entra sem repetir', await p.evaluate('dados.noticias.length') == total + 6 and await a.aviso() == '6 notícias novas'); confere('A leitura fica no lugar, com o cartão aberto', abs(y1 - y0) < 1.5 and await c.evaluate('d => d.open'), f'{y0:.0f} -> {y1:.0f}')
    a.offline = True; await p.evaluate('atualizar()'); confere('Sem internet', 'Não deu para atualizar' in await a.aviso() and await p.locator('#lista .card').count() > 0)
    a.offline, a.versao = False, 'Fri, 01 Jan 2100 00:00:00 GMT'; await p.evaluate('void atualizar()'); await p.wait_for_function('window.mesma === undefined'); confere('Versão nova do app recarrega na mesma aba', p.url.endswith('#medicos/novidades') and not a.erros, str(a.erros))

async def guia(nav):
    a = App(); p = await a.abre(nav, '#geral/guia'); c = p.locator('#parte .card').first
    for s in ('> summary', '.dobra > summary'): await c.locator(s).first.click(); await p.wait_for_timeout(450)
    a.robo = robo(12); a.robo['itens'][11]['tema'] = await c.evaluate("d => d.id.replace('tema-', '')"); antes = await c.locator('.topo-card').inner_text(); await p.evaluate('atualizar()'); c = p.locator('#parte .card').first
    confere('Tema aberto continua aberto quando chega notícia dele', await c.evaluate('d => d.open') and await c.locator('.topo-card').inner_text() != antes and not a.erros, str(a.erros))
    confere('A dobra de dentro também, e só a dele', await p.evaluate("[...tela.querySelectorAll('.dobra[open]')].map(d => d.closest('.card').id).join()") == await c.get_attribute('id'))

async def enxutas(nav):
    a = App(); p = await a.abre(nav, '#geral/novidades'); a.robo = robo(30); await p.evaluate('atualizar()'); g = p.locator('#lista .grupo').first
    confere('Dia cheio mostra 3 da imprensa e guarda o resto', await g.locator('> .robo').count() == 3 and await g.locator('.resto .robo').count() == 12)
    await p.fill('#busca', 'notícia de teste'); confere('A busca mostra tudo', await p.locator('#lista .robo').count() == 15 and await p.locator('.resto').count() == 0)
    temas = []
    for r in ('medicos', 'geral'): await p.evaluate(f"location.hash = '#{r}/guia'"); await p.wait_for_timeout(500); temas += await p.evaluate("[...document.querySelectorAll('#parte > .grupo > .card')].map(d => d.id.slice(5))")
    confere('Todo tema do guia aparece uma vez', sorted(temas) == sorted(await p.evaluate('dados.guia.map(t => t.id)')))
    await p.evaluate("dados.guia[0].id = 'tema-novo'; location.hash = '#prazos'"); await p.wait_for_timeout(500)
    confere('Nenhum prazo some ao juntar por data', await p.evaluate("(d => d.length === new Set(d).size && tela.querySelectorAll('.prazo .dobra').length === prazosFuturos().length)([...tela.querySelectorAll('.prazo time')].map(t => t.dateTime))"))
    await p.evaluate("location.hash = '#medicos/guia'"); await p.wait_for_timeout(500); confere('Tema sem assunto cai em Outros temas', await p.locator('.dia', has_text='Outros temas').count() == 1 and await p.locator('#tema-tema-novo').count() == 1 and not a.erros, str(a.erros))

async def transicoes(nav):
    a = App(); p = await a.abre(nav, '#inicio')
    for h in ('circular', 'geral', 'medicos', 'inicio', 'geral/guia', 'medicos/guia', 'medicos/casos', 'medicos/novidades'): await p.evaluate(f"location.hash = '#{h}'"); await p.wait_for_timeout(25)
    largura = await p.evaluate('document.documentElement.scrollWidth'); await p.wait_for_timeout(900)
    confere('Trocas rápidas terminam certas', await p.evaluate("bolha.x === 100 && !document.querySelector('.saindo') && document.querySelector('.seg a[aria-current]').hash === '#medicos/novidades'") and largura == 390)
    c = p.locator('#lista .card').first; alturas = await c.evaluate("d => new Promise(ok => { const r = [d.offsetHeight]; d.firstChild.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, detail: 1 })); const q = () => { r.push(d.offsetHeight); d.classList.contains('mexe') ? requestAnimationFrame(q) : ok(r) }; requestAnimationFrame(q) })")
    confere('Cartão abre crescendo', alturas == sorted(alturas) and len(set(alturas)) > 5 and await c.evaluate('d => d.open'), f'{alturas[0]} -> {alturas[-1]}')
    await c.locator('summary').focus(); await p.keyboard.press('Enter'); confere('Pelo teclado fecha na hora', await c.evaluate('d => !d.open') and not a.erros, str(a.erros))
    a = App(); p = await a.abre(nav, '#inicio', reduced_motion='reduce'); await p.evaluate("location.hash = '#prazos'"); await p.wait_for_timeout(30)
    confere('Movimento reduzido: nada desliza', await p.evaluate("bolha.x === 300 && tela.getAnimations({ subtree: true }).every(a => a.effect.getKeyframes().every(k => k.transform === 'none'))"))

async def circular(nav):
    a = App(); p = await a.abre(nav, '#circular'); await p.locator('.escolha input').first.check(); d = p.locator('#revisao details').first; await d.locator('summary').click(); await p.wait_for_timeout(450)
    t = d.locator('textarea').nth(2); await t.fill('Texto da pessoa'); a.robo = robo(12); await p.evaluate('atualizar()')
    confere('Atualizar não apaga o que está sendo digitado', await t.input_value() == 'Texto da pessoa' and await t.evaluate('e => e === document.activeElement') and 'Notícia de teste 11' in await p.inner_text('#lista'))
    await p.get_by_role('button', name='Gerar o PDF').click(); await p.wait_for_function('pdf', timeout=20000); await p.reload(); await p.wait_for_selector('.escolha'); confere('PDF sai e o rascunho sobrevive ao fechar', await p.inner_text('#conta') == '1' and not a.erros, str(a.erros))

async def main():
    async with async_playwright() as pw:
        nav = await pw.chromium.launch(channel='msedge')
        for r in await asyncio.gather(puxar(nav), dedo_na_tela(nav), atualizar(nav), guia(nav), enxutas(nav), transicoes(nav), circular(nav), return_exceptions=True):
            if isinstance(r, Exception): confere(type(r).__name__, False, str(r)[:500])
        await nav.close()
    raise SystemExit(f'{len(falhas)} falhas' if falhas else 0)
asyncio.run(main())

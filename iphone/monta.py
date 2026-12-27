# Cada ícone é instalado de uma página leve com o mesmo <head> do app e, depois do /troca, abre o app inteiro:
# va = versão no ar; vc = ícone já instalado que recebe a correção; vg = ícone novo, instalado já com a correção
import pathlib, shutil
sai = pathlib.Path('/tmp/site'); shutil.rmtree(sai, ignore_errors=True)
no_ar, nova = (pathlib.Path(a).read_text(encoding='utf-8') for a in ('index.html', 'iphone/novo.html'))
assert 'black-translucent">' in no_ar and 'content="default"' in nova
def faz(pasta, nome, html):
    d = sai / pasta; d.mkdir(parents=True)
    for a in ['circular.js', 'logo-orteconte.png', 'icon-180.png', 'icon-192.png', 'icon-512.png', 'data']: (shutil.copytree if pathlib.Path(a).is_dir() else shutil.copy2)(a, d / a)
    assert html.count('content="Reforma Saúde"') == 1; (d / 'index.html').write_text(html.replace('content="Reforma Saúde"', f'content="{nome}"'), encoding='utf-8')
    m = pathlib.Path('manifest.webmanifest').read_text(encoding='utf-8'); (d / 'manifest.webmanifest').write_text(m.replace('Reforma Tributária | Orteconte Contabilidade', nome).replace('Reforma Saúde', nome), encoding='utf-8')
leve = lambda html: html[:html.index('<style>')] + '</head><body style="margin:0;background:#17557F;color:#fff"><h1>ok</h1></body></html>'
for v, icone, app in (('va', no_ar, no_ar), ('vc', no_ar, nova), ('vg', nova, nova)): faz(v + '_velho', v, leve(icone)); faz(v + '_novo', v, app)

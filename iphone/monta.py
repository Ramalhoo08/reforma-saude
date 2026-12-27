# Monta as versões do app que o teste vai instalar pelo Safari
import pathlib, shutil
sai = pathlib.Path('/tmp/site'); shutil.rmtree(sai, ignore_errors=True)
def faz(pasta, nome, *trocas):
    d = sai / pasta; d.mkdir(parents=True)
    for a in ['circular.js', 'logo-orteconte.png', 'icon-180.png', 'icon-192.png', 'icon-512.png', 'data']: (shutil.copytree if pathlib.Path(a).is_dir() else shutil.copy2)(a, d / a)
    t = pathlib.Path('index.html').read_text(encoding='utf-8')
    for de, para in [('content="Reforma Saúde"', f'content="{nome}"'), *trocas]:
        assert t.count(de) == 1, (pasta, de, t.count(de)); t = t.replace(de, para)
    (d / 'index.html').write_text(t, encoding='utf-8')
    m = pathlib.Path('manifest.webmanifest').read_text(encoding='utf-8')
    (d / 'manifest.webmanifest').write_text(m.replace('Reforma Tributária | Orteconte Contabilidade', nome).replace('Reforma Saúde', nome), encoding='utf-8')
TAG = [('content="black-translucent"', 'content="default"')]
AZUL = [('body { margin: 0; background: var(--zebra);', 'body { margin: 0; background: linear-gradient(var(--zebra), var(--zebra)) var(--titulo);')]
DESCE = [('--topo: calc(64px + env(safe-area-inset-top, 0px));', '--topo: calc(64px + env(safe-area-inset-top, 0px) * 1.5);'), ('color: var(--branco); padding-top: env(safe-area-inset-top, 0px) }', 'color: var(--branco); padding-top: calc(env(safe-area-inset-top, 0px) * 1.5) }')]
SEM = [(',viewport-fit=cover', '')]
faz('va', 'va')                       # como está no ar
faz('vb', 'vb', *TAG)                 # só a etiqueta nova
faz('ve', 've', *TAG, *AZUL, *DESCE)  # etiqueta nova e os dois ajustes
for v, t in {'vc': AZUL, 'vd': AZUL + DESCE, 'vf': AZUL + SEM}.items(): faz(v + '_velho', v); faz(v + '_novo', v, *t)  # instalada como está no ar e atualizada depois

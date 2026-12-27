# Reserva: grava os ícones direto no aparelho simulado, no formato que o próprio iPhone gravou na instalação pelo Safari
import pathlib, plistlib, shutil, sys, uuid
raiz = pathlib.Path.home() / 'Library/Developer/CoreSimulator/Devices' / sys.argv[1] / 'data/Library/WebClips'
for v, estilo in (('va', 'LegacyBlackTranslucent'), ('vc', 'LegacyBlackTranslucent'), ('vg', 'Default')):
    u = uuid.uuid4().hex.upper(); d = raiz / f'{u}.webclip'; d.mkdir(parents=True); shutil.copy('icon-180.png', d / 'icon.png')
    plistlib.dump({'ApplicationBundleVersion': 1, 'ClassicMode': False, 'ConfigurationIsManaged': False, 'ContentMode': 'UIWebClipContentModeRecommended', 'Eligibility': 0, 'FullScreen': True, 'IconIsPrecomposed': False,
        'IconIsScreenShotBased': False, 'IgnoreManifestScope': False, 'IsAppClip': False, 'Orientations': 0, 'PlaceholderBundleIdentifier': f'com.apple.WebKit.PushBundle.{u}', 'ScenelessBackgroundLaunch': False, 'Title': 'd' + v[1],
        'TrustedClientBundleIdentifiers': ['com.apple.mobilesafari'], 'URL': f'http://localhost:8000/{v}/?disco', 'WebClipStatusBarStyle': 'UIWebClipStatusBarStyle' + estilo}, open(d / 'Info.plist', 'wb'))

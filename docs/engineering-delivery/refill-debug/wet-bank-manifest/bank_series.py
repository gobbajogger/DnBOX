"""Separate replay evidence produced by different emulator references."""
SERIES=('legacy','corrected')
RUNNERS={'legacy':('fm1-live-bank','a19e3ebe167707cfee8f6073a181ff9813675efa530e8df21d1464043d3b0f55'),
         'corrected':('fm1-live-strict-peer','4e27cbd65e6b5643f7f25978fa6b8e263f7d037e72cca3465dd5e52205eeaa13')}
def capture_key(series,model,a,b):
    if series not in SERIES or model not in ('pro','elite'):
        raise ValueError('unrecognized emulator series or model')
    prefix='' if series=='legacy' else 'strict-peer-screen-'
    return f'{prefix}{model}-{a}-{b}'

"""Separate replay evidence produced by different emulator references."""
SERIES=('legacy','corrected')
RUNNERS={'legacy':('fm1-live-bank','a19e3ebe167707cfee8f6073a181ff9813675efa530e8df21d1464043d3b0f55'),
         'corrected':('fm1-live-strict-peer-rebuilt','673ae8f6264f9d69b9b60994ed51a9a55cb48640b722b1e0e01798d9ce079f7e')}
def capture_key(series,model,a,b):
    if series not in SERIES or model not in ('pro','elite'):
        raise ValueError('unrecognized emulator series or model')
    prefix='' if series=='legacy' else 'strict-peer-rebuilt-k2-triangle-gate-'
    return f'{prefix}{model}-{a}-{b}'

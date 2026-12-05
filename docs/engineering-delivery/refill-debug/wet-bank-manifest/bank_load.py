"""Admission for the bank's forced six-voice wet discovery profile."""
import math,struct
NOTES=(48,52,55,59,62,65)
def actual_wet(field, program):
    b=field.split('/')
    if len(b)!=10:
        raise ValueError('Unexpected callback lane encoding')
    if int(b[0])!=program-1 or tuple(int(v) for v in b[6].split(';') if v)!=NOTES:
        return False
    for channel_pair in b[8:]:
        values=[struct.unpack('<f',int(v,16).to_bytes(4,'little'))[0] for v in channel_pair.split(':')]
        if len(values)!=2 or not all(map(math.isfinite,values)) or not any(values):
            return False
    return True

def first_full(rows, programs):
    return next((row for row in rows if row[0]=='end' and row[7]==0
                 and all(actual_wet(f,p) for f,p in zip(row[10:12],programs,strict=True))),None)

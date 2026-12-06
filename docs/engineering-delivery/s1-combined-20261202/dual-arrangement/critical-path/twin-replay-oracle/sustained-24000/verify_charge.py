import re,sys,collections
logs=open(sys.argv[1]).read().splitlines()
charge=[tuple(map(int,m.groups())) for l in logs if (m:=re.match(r'^twin-charge-finish,(\d+),(\d+),(\d+)$',l))]
leaves=[tuple(map(int,m.groups())) for l in logs if (m:=re.match(r'^twin-replayed,(\d+),(\d+),(\d+)$',l))]
sched=[tuple(map(int,m.groups())) for l in logs if (m:=re.match(r'^twin-scheduler-charge,(\d+),(\d+),(\d+)$',l))]
us=int(sys.argv[2]); ticks=us*2880
assert leaves
if us:
    assert len(leaves)==len(charge), (len(leaves),len(charge))
    assert all(a<=b and b-a>=c and c==ticks and b==l[0] for (a,b,c),l in zip(charge,leaves))
    assert len(sched)==len(leaves)
    assert all(a<=start<=finish<=b and finish-start>=debit and debit==c
      for (a,b,c),(start,finish,debit) in zip(charge,sched))
    schedule=[finish-start-debit for start,finish,debit in sched]
    print('scheduler above-debit ticks',min(schedule),max(schedule))
    overheads=[b-a-c for a,b,c in charge]
    print(f'{len(leaves)} eligible transfers charged {us} us each; callback reentry adds {min(overheads)}..{max(overheads)} ticks')
else:
    assert not charge
    print(f'{len(leaves)} eligible transfers, zero explicit debit')
for x in [0x1c3b87c,0x1c3b600,0x1c3b6f8]:
    print(hex(x),[l for l in logs if re.match(fr'^dnbox-stage \d+ {x:x} ',l)][-4:])
print('max changed bytes',max(x[2] for x in leaves))

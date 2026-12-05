"""Host-only safety model. Ticks are caller-supplied bounds, not DSP estimates."""
from dataclasses import dataclass
from enum import Enum, auto


class Rejected(ValueError):
    pass


class State(Enum):
    UNCOMMITTED=auto()
    PEER_ROOM=auto()
    SOURCE_ROOM=auto()
    READY=auto()
    FAILED=auto()


@dataclass(frozen=True)
class Key:
    generation:int
    owner:int
    frames:int


class Span:
    """Source owns dry/post-delay; owner of Room is committed once per span.

    Publishes fixed contiguous tiles into immutable storage. This is an
    ownership model, not a claim that native storage, cache, or clock suffice.
    """
    def __init__(self,key,initial,room_step,*,tile,depth,deadline,pending_limit,cycle_limit):
        if not 1<=key.frames<=256 or key.generation<=0 or key.owner<=0 or not (
              1<=tile<=32 and 1<=depth<=32 and deadline>0 and pending_limit>0 and cycle_limit>0):
            raise Rejected('bad admission')
        self.key=key; self.initial=initial; self.history=initial; self.step=room_step
        self.tile=tile; self.depth=depth; self.deadline=deadline
        self.pending_limit=pending_limit; self.cycle_limit=cycle_limit
        self.state=State.UNCOMMITTED; self.published=0; self.committed=0
        self.pending=[]; self.output=[]; self.source_done=False; self.tick=0
        self.service_cycles=0; self.highwater=0; self.fallback_used=False
        self.failure=None

    def check(self,key,now):
        if key!=self.key or now<self.tick:
            raise Rejected('wrong generation/owner/length or nonmonotone clock')
        if self.state in (State.FAILED,State.READY):
            raise Rejected('terminal span')
        if now>self.deadline:
            self.timeout(key,now)
            raise Rejected('deadline elapsed')
        self.tick=now

    def fault(self,why):
        self.state=State.FAILED
        self.failure=why
        raise Rejected(why)

    def timeout(self,key,now):
        if key!=self.key or now<self.tick or now<=self.deadline or self.state in (State.FAILED,State.READY):
            raise Rejected('illegal timeout')
        if self.state is State.UNCOMMITTED:
            # No output/Room progress exists. Only source fallback is allowed.
            self.fallback(key)
        self.tick=now
        self.fault('over deadline; no PCM admitted')

    def fallback(self,key):
        if key!=self.key or self.state is not State.UNCOMMITTED or self.published or self.committed:
            raise Rejected('fallback after first publication or stale generation')
        self.state=State.SOURCE_ROOM
        self.fallback_used=True

    @staticmethod
    def freeze(terms):
        try:
            records=tuple(tuple(x) for x in terms)
        except TypeError as e:
            raise Rejected('invalid stereo/wet payload') from e
        if any(len(x)!=3 or any(type(v) is not int or not 0<=v<2**32 for v in x) for x in records):
            raise Rejected('expected raw L/R/wet control words')
        return records

    def publish(self,key,first,terms,now,*,actor='source'):
        if actor!='source':
            raise Rejected('only the dry source can publish')
        self.check(key,now)
        if self.state not in (State.UNCOMMITTED,State.PEER_ROOM) or self.source_done:
            raise Rejected('source may not publish')
        records=self.freeze(terms)
        if first!=self.published or first>=key.frames or len(records)!=min(self.tile,key.frames-first):
            raise Rejected('gap, replay or noncanonical range')
        if len(self.pending)>=self.depth:
            raise Rejected('no credit: retry without changing source or Room')
        if self.pending and now-self.pending[0][2]>self.pending_limit:
            self.fault('pending service age exceeded')
        # Single-point commitment is conceptual; native implementation needs
        # release/acquire and ownership protection before exposing this range.
        self.state=State.PEER_ROOM
        self.pending.append((first,records,now))
        self.published+=len(records)
        self.highwater=max(self.highwater,len(self.pending))

    def consume(self,key,now,cost,*,actor='peer'):
        self.check(key,now)
        if actor!='peer' or self.state is not State.PEER_ROOM or not self.pending:
            raise Rejected('not Room owner or no pending tile')
        first,terms,ready=self.pending[0]
        if first!=self.committed: self.fault('bad consume cursor')
        if (cost<=0 or self.service_cycles+cost>self.cycle_limit or
            now+cost-ready>self.pending_limit or now+cost>self.deadline):
            self.fault('service bounds violated after ownership commitment')
        try:
            self.run_ordered(terms)
        except Exception:
            self.fault('Room recurrence failed after ownership commitment')
        self.pending.pop(0)
        self.committed+=len(terms)
        self.service_cycles+=cost
        self.tick=now+cost

    def run_ordered(self,terms):
        # Immutable states/terms for tests. Commit only consumed ranges;
        # effect recurrence order must never depend on the tile shape.
        for x in terms:
            self.history,y=self.step(self.history,x)
            self.output.append(y)

    def dry_ack(self,key,now):
        self.check(key,now)
        if self.state is not State.PEER_ROOM or self.published!=key.frames or self.source_done:
            raise Rejected('premature or duplicate dry ACK')
        self.source_done=True

    def room_ack(self,key,now):
        self.check(key,now)
        if self.state is not State.PEER_ROOM or not self.source_done or self.pending or self.committed!=key.frames:
            raise Rejected('premature Room/mix ACK')
        self.state=State.READY
        return tuple(self.output),self.history

    def source_fallback_render(self,key,terms,now,cost):
        self.check(key,now)
        if self.state is not State.SOURCE_ROOM or self.history!=self.initial:
            raise Rejected('source does not own untouched Room')
        terms=self.freeze(terms)
        if len(terms)!=key.frames or not 0<cost<=self.cycle_limit or now+cost>self.deadline:
            self.fault('fallback cannot meet exact coverage or budget')
        try:
            self.run_ordered(terms)
        except Exception:
            self.fault('source Room recurrence failed')
        self.committed=key.frames
        self.tick=now+cost
        self.state=State.READY
        return tuple(self.output),self.history

    def mix(self,key):
        if key!=self.key or self.state is not State.READY or self.committed!=key.frames:
            raise Rejected('B Room state not finally acknowledged; no ordered mix')
        return tuple(self.output)

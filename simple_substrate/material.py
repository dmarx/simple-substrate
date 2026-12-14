"""Native attributed material values, not a standalone persistence API.

All offsets count Unicode code points; intervals are nonempty and half-open.
Only the store creates persisted occurrences and revision correspondence.
"""
from dataclasses import dataclass
from uuid import UUID


class SubstrateError(ValueError):
    pass


class Conflict(SubstrateError):
    pass


class Missing(SubstrateError):
    pass


def text_value(value):
    if not isinstance(value,str) or "\x00" in value or any(0xD800<=ord(c)<=0xDFFF for c in value):
        raise SubstrateError("expected Unicode text without NUL or lone surrogates")
    return value


def identity(value):
    if not isinstance(value,UUID):raise TypeError("expected UUID")


@dataclass(frozen=True,slots=True)
class Interval:
    start:int
    end:int
    def __post_init__(self):
        if type(self.start) is not int or type(self.end) is not int or not 0<=self.start<self.end:
            raise SubstrateError("invalid nonempty half-open interval")
    def __len__(self):return self.end-self.start


@dataclass(frozen=True,slots=True)
class FragmentAddress:
    fragment:UUID
    def __post_init__(self):identity(self.fragment)


@dataclass(frozen=True,slots=True)
class CompositionAddress:
    composition:UUID
    revision:int
    def __post_init__(self):
        identity(self.composition)
        if type(self.revision) is not int or self.revision<1:
            raise SubstrateError("invalid revision")


Address=FragmentAddress|CompositionAddress


@dataclass(frozen=True,slots=True)
class Selection:
    target:Address
    intervals:tuple[Interval,...]
    def __post_init__(self):
        if not isinstance(self.target,(FragmentAddress,CompositionAddress)):
            raise TypeError("expected exact address")
        if type(self.intervals) is not tuple or not self.intervals:
            raise SubstrateError("selection requires nonempty interval tuple")
        end=0
        for interval in self.intervals:
            if not isinstance(interval,Interval) or interval.start<end:
                raise SubstrateError("selection intervals must be ordered and nonoverlapping")
            end=interval.end


@dataclass(frozen=True,slots=True)
class Fragment:
    id:UUID
    text:str
    authors:tuple[str,...]
    source:str|None=None
    def __post_init__(self):
        identity(self.id)
        text_value(self.text)
        if type(self.authors) is not tuple or not self.authors:
            raise SubstrateError("at least one author required")
        for author in self.authors:
            if not text_value(author).strip():raise SubstrateError("empty author")
        if self.source is not None:text_value(self.source)


@dataclass(frozen=True,slots=True)
class Origin:
    """Immediate exact correspondence in an earlier composition occurrence."""
    address:CompositionAddress
    placement:UUID
    interval:Interval


@dataclass(frozen=True,slots=True)
class Placement:
    id:UUID
    fragment:UUID
    interval:Interval
    origin:Origin|None=None
    def __len__(self):return len(self.interval)


@dataclass(frozen=True,slots=True)
class CompositionRevision:
    address:CompositionAddress
    placements:tuple[Placement,...]
    def __len__(self):return sum(map(len,self.placements))


@dataclass(frozen=True,slots=True)
class SourceSpan:
    output:Interval
    fragment:UUID
    interval:Interval
    occurrence:Origin|None


@dataclass(frozen=True,slots=True)
class Material:
    """Detached rendered result with exact leaf and selected occurrence map."""
    text:str
    spans:tuple[SourceSpan,...]


def cut(placements,start,end):
    """Yield each intersecting placement and absolute/leaf intervals."""
    offset=0
    for p in placements:
        stop=offset+len(p)
        a,b=max(start,offset),min(end,stop)
        if a<b:
            yield p,Interval(a,b),Interval(p.interval.start+a-offset,p.interval.start+b-offset)
        offset=stop

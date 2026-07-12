import os
from collections import OrderedDict, deque
from typing import Deque, Dict

from shared.log_schema import LogPacket

MAX_CORRELATIONS = int(os.getenv("MAX_CORRELATIONS", "2000"))
MAX_PACKETS_PER_CORRELATION = int(os.getenv("MAX_PACKETS_PER_CORRELATION", "100"))
MAX_GLOBAL_PACKETS = int(os.getenv("MAX_GLOBAL_PACKETS", "10000"))

STORE: "OrderedDict[str, Deque[LogPacket]]" = OrderedDict()
ALL_PACKETS: Deque[LogPacket] = deque(maxlen=MAX_GLOBAL_PACKETS)

def append(packet: LogPacket) -> None:
    cid = packet.correlation_id
    if cid not in STORE:
        STORE[cid] = deque(maxlen=MAX_PACKETS_PER_CORRELATION)
    STORE[cid].append(packet)
    STORE.move_to_end(cid)
    while len(STORE) > MAX_CORRELATIONS:
        STORE.popitem(last=False)
    ALL_PACKETS.append(packet)

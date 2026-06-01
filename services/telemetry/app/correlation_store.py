from typing import Dict, List
from shared.log_schema import LogPacket

STORE: Dict[str, List[LogPacket]] = {}
ALL_PACKETS: List[LogPacket] = []   # for global rule evaluation

def append(packet: LogPacket) -> None:
    cid = packet.correlation_id
    if cid not in STORE:
        STORE[cid] = []
    STORE[cid].append(packet)
    ALL_PACKETS.append(packet)
    if len(ALL_PACKETS) > 10000:   # cap memory at 10k packets
        ALL_PACKETS.pop(0)

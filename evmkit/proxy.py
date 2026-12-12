"""Storage slot identifiers and strict address decoding for common proxies."""
from web3 import Web3

from .common import address, hexdata, require


def eip1967_slot(name):
    return hex(int.from_bytes(Web3.keccak(text=f"eip1967.proxy.{name}"), "big") - 1)


IMPLEMENTATION_SLOT = eip1967_slot("implementation")
BEACON_SLOT = eip1967_slot("beacon")
PROXIABLE_SLOT = Web3.to_hex(Web3.keccak(text="PROXIABLE"))
ZEPPELIN_IMPLEMENTATION_SLOT = Web3.to_hex(Web3.keccak(text="org.zeppelinos.proxy.implementation"))
ZEPPELIN_ADMIN_SLOT = Web3.to_hex(Web3.keccak(text="org.zeppelinos.proxy.admin"))


def slot_address(raw):
    raw = hexdata(raw)
    require(len(raw) == 66 and int(raw[2:26], 16) == 0, "Invalid proxy address slot", "INVALID_RESPONSE")
    return address("0x" + raw[-40:]) if int(raw, 16) else None

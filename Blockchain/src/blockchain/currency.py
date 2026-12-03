


import json, hashlib
from ecdsa import SigningKey, SECP256k1
import hashlib


def sha256_hex(b): return hashlib.sha256(b).hexdigest()

def generate_wallet():
    sk = SigningKey.generate(curve=SECP256k1)
    vk = sk.get_verifying_key()
    address = sha256_hex(vk.to_string())[:40]
    return sk, vk, address





class TxOutput:
    def __init__(self, value, recipient):
        self.value = value
        self.recipient = recipient

class TxInput:
    def __init__(self, prev_tx, prev_index, signature, pubkey):
        self.prev_tx = prev_tx
        self.prev_index = prev_index
        self.signature = signature
        self.pubkey = pubkey

class Transaction:
    def __init__(self, inputs, outputs):
        self.inputs = inputs
        self.outputs = outputs

class UTXOPool:
    def __init__(self):
        self.utxos = {} # (tx_id, index): TxOutput


def tx_hash(tx):
    return hashlib.sha256(json.dumps(tx,sort_keys=True).encode()).hexdigest()


# Coinbase: creates new coins without inputs
#coinbase_tx = {
#"inputs": [],
#"outputs": [{"value": 50, "recipient": "Alice"}]
#}


txid = tx_hash(coinbase_tx)
utxos = {(txid, 0): TxOutput(50, "Alice")}


def sign(sk, message):
    return sk.sign(message.encode()).hex()

def verify(vk, signature_hex, message):
    try:
        vk.verify(bytes.fromhex(signature_hex), message.encode())
        return True
    except:
        return False









def validate_transaction(tx, utxos):
    total_in, total_out = 0, 0
    for i, inp in enumerate(tx.inputs):
        key = (inp.prev_tx, inp.prev_index)
        utxo = utxos.get(key)
        if not utxo:
            print("Invalid input: spent or unknown UTXO")
            return False
        addr = sha256_hex(bytes.fromhex(inp.pubkey))[:40]
        if addr != utxo.recipient:
            print("Signature does not match owner.")
            return False
        if not verify(VerifyingKey.from_string(bytes.fromhex(inp.pubkey),curve=SECP256k1),inp.signature, tx_hash(tx.to_dict())):
            print("Invalid signature")
            return False
        total_in += utxo.value
    total_out = sum(o.value for o in tx.outputs)
    if total_out > total_in:
        print("Overspending!")
        return False
    return True




alice_sk, alice_vk, alice_address = generate_wallet()
bob_sk, bob_vk, bob_address = generate_wallet()
carol_sk, carol_vk, carol_address = generate_wallet()

pool = UTXOPool()

coinbase = {
    "inputs": [],
    "outputs": [
        {"value": 50, "recipient": alice_address}
    ]
}

coinbase_id = tx_hash(coinbase)

pool.utxos[(coinbase_id, 0)] = TxOutput(
    50, alice_address
)


tx1 = make_payment(
    pool, alice_sk, alice_address, bob_address, 30
)

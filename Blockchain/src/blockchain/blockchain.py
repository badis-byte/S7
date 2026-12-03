from time import time
from flask import Flask, jsonify, request
from merkle import MerkleTree, verify_merkle_proof
from uuid import uuid4
import hashlib
import json







class BlockChain:
    def __init__(self, difficulty=4):
        self.chain = list()
        self.difficulty = difficulty
        genesis_block = self.create_block(proof=1, previous_hash='0')


    def create_block(self, proof=1, previous_hash='0', transactions=None):
        """Create a new block and add it to the blockchain"""

        index= len(self.chain)
        timestamp = time()
        proof = proof
        previous_hash = previous_hash
        transactions = transactions or []

        tree = MerkleTree(transactions)




        block = {
            'index': index,
            'timestamp' : timestamp,
            'proof' : proof,
            'previous_hash' : previous_hash,
            'root' : tree.root,
            'tree': tree.tree,
        }
        self.chain.append(block)


        return block

    def print_previous_block(self):
        """Return the last block in the blockchain"""

        return self.chain[-1]
    

    def proof_of_work(self, previous_proof):
        """Implement the PoW algorithm to find a valid proof"""

        new_proof = 1
        valid_proof = False
        mixed_proofs = str(new_proof)+str(previous_proof)

        while not valid_proof:
            hash_value = hashlib.sha256(mixed_proofs.encode()).hexdigest()

            if hash_value[:self.difficulty] == '0' * self.difficulty:
                valid_proof = True

            else:
                new_proof += 1
                mixed_proofs = str(new_proof)+str(previous_proof)

        return new_proof

    def hash(self, block):
        """Hash a block into a unique fingerprint"""

        encoded_block = json.dumps(block, sort_keys=True).encode()
        return hashlib.sha256(encoded_block).hexdigest()

    def chain_valid(self, chain):
        """Validate the entire blockchain for integrity"""

        for i in range(1, len(chain)):
            current_block = chain[i]
            previous_block = chain[i-1]

            if current_block['previous_hash'] != self.hash(previous_block): return False

            mixed_proofs = str(current_block['proof'])+str(previous_block['proof'])
            hash_value = hashlib.sha256(mixed_proofs.encode()).hexdigest()
            if hash_value[:4] != '0000': return False

        return True
            




    

























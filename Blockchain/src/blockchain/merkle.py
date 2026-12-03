import hashlib
import json





class MerkleTree:
    def __init__(self, transactions):
        self.tree = {}
        self.transactions = transactions
        self.depth = len(transactions) // 2
        self.root = self.build_merkle_tree()
        pass

    def sha256(self, data):
        return hashlib.sha256(data.encode()).hexdigest()

    def build_merkle_tree(self):
        transactions = self.transactions
        if len(transactions) == 1:
            return transactions[0]
        if len(transactions) % 2 != 0:
            transactions.append(transactions[-1])

        new_level = []

        for i in range(0, len(transactions), 2):
            combined_hash = self.sha256(transactions[i] + transactions[i+1])
            new_level.append(combined_hash)

        self.tree[len(self.tree)] = new_level

        return self.build_merkle_tree(new_level)


    def merkle_proof(self, target_transaction):
        if target_transaction not in self.transactions:
            return None

        proof = []
        for i in range(len(self.tree)):
            level = self.tree[i]
            if target_transaction in level:
                index = level.index(target_transaction)
                if index % 2 == 0:
                    proof.append((level[index + 1], False))  # False indicates the sibling is the right child
                else:
                    proof.append((level[index - 1], True))   # True indicates the sibling is the left child
        return proof





def verify_merkle_proof(proof, target_tx, root):
    current_hash = target_tx
    for sibling_hash, is_left_child in proof:
        if is_left_child:
            current_hash = hashlib.sha256(sibling_hash.encode() + current_hash.encode()).hexdigest()
        else:
            current_hash = hashlib.sha256(current_hash.encode() + sibling_hash.encode()).hexdigest()
    return current_hash == root





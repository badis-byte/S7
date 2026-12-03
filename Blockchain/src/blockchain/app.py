
from flask import Flask, jsonify
from blockchain import BlockChain





app = Flask(__name__)

blockchain = BlockChain()



@app.route('/mine_block', methods=['GET'])
def mining():
    last_block = blockchain.print_previous_block()
    previous_proof = last_block['proof']
    new_proof = blockchain.proof_of_work(previous_proof)
    previous_hash = blockchain.hash(last_block)
    new_block =blockchain.create_block(proof=new_proof, previous_hash=previous_hash)
    result = {
        'message' : 'A block was just created',
        'index' : new_block['index'],
        'timestamp' : new_block['timestamp'],
        'proof' : new_block['proof'],
        'previous_hash' : new_block['previous_hash']
    }

    return jsonify(result), 200

@app.route('/get_chain', methods=['GET'])
def get_chain():
    response = {
        'chain' : blockchain.chain,
        'length' : len(blockchain.chain)
    }
    return jsonify(response), 200

@app.route('/valid', methods=['GET'])
def is_valid():
    result = blockchain.chain_valid(blockchain.chain)
    if result:
        response = {'message' : 'The blockchain is valid'}
    else:
        response = {'message' : 'The blockchain is not valid'}
    return jsonify(response), 200


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)


























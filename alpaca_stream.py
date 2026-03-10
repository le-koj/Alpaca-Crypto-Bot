from websocket import create_connection
import simplejson as json
import env
import pprint

# create connection to websocket
uri = 'wss://stream.data.alpaca.markets/v1beta1/crypto?exchanges=CBSE'
socket_conn = create_connection(uri)

print(socket_conn.status)

# authenticate with the server
auth_message = {"action":"auth", "key": env.PAPER_API_KEY_ID, "secret": env.PAPER_API_SECRET_KEY}
socket_conn.send(json.dumps(auth_message))

subscription = {"action":"subscribe","trades":["BTCUSD"]}
socket_conn.send(json.dumps(subscription))
while True:
    data = json.loads(socket_conn.recv())
    pprint.pprint(data[0])

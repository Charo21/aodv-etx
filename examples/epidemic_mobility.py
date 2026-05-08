"""Epidemic routing over a mobile DTN using continuous mobility model."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pywisim import EventLoop, Node, WirelessNetwork
from mobility import MobilityManager

class EpidemicNode(Node):
    def __init__(self, nid):
        super().__init__(nid)
        self.buffer = set()                        # message IDs this node carries
        self.last_exchange = {}                    # {neighbor: time} - avoid repeated exchanges

    def inject(self, mid):
        self.buffer.add(mid)
        self.net.log(f"{self.nid}: originated '{mid}'")

    def on_receive(self, msg, sender):
        if msg[0] == 'SUMMARY':                    # summary vector exchange
            _, remote_msgs = msg
            # send messages the other node doesn't have
            for mid in self.buffer:
                if mid not in remote_msgs:
                    self.unicast(sender, ('DATA', mid))
        elif msg[0] == 'DATA' and msg[1] not in self.buffer:
            self.buffer.add(msg[1])
            self.net.log(f"  {self.nid} got '{msg[1]}' from {sender}")

    def exchange_with_neighbors(self):
        """Proactively exchange with neighbors in range."""
        neighbors = self.net.neighbors(self.nid)
        current_time = self.net.loop.time

        for nbr in neighbors:
            # avoid repeated exchanges within short time window
            last_time = self.last_exchange.get(nbr, -999)
            if current_time - last_time < 0.5:     # 0.5s cooldown
                continue

            self.last_exchange[nbr] = current_time
            # send summary vector to trigger exchange
            self.unicast(nbr, ('SUMMARY', self.buffer))

# --- setup: 8 nodes in 20x20 area ---
loop = EventLoop()
net = WirelessNetwork(loop, tx_range=3.0, tx_time=0.01, loss=0.0, seed=42, verbose=False)

# initialize nodes at random positions
import random
random.seed(42)
for nid in 'ABCDEFGH':
    x, y = random.uniform(0, 20), random.uniform(0, 20)
    net.add_node(EpidemicNode(nid), x, y)

# mobility: random waypoint model
mob = MobilityManager(net, interval=0.5, speed=1.0, bounds=(20, 20))

# A originates a file at t=0.1
loop.schedule(0.1, net.nodes['A'].inject, 'file.pdf')

# periodic exchange attempts - each node tries to exchange with neighbors
def periodic_exchange():
    for node in net.nodes.values():
        node.exchange_with_neighbors()
    loop.schedule(0.5, periodic_exchange)

loop.schedule(0.5, periodic_exchange)

# periodic status checks
done = False
def status():
    global done
    if done: return
    have = sorted(n for n in net.nodes if net.nodes[n].buffer)
    print(f"\n  Status (t={loop.time:.1f}): {len(have)}/{len(net.nodes)} nodes have file: {have}")

    # show some position info
    for nid in 'ABCDEFGH':
        pos = tuple(round(c, 1) for c in net.pos[nid])
        nbrs = net.neighbors(nid)
        print(f"    {nid} at {pos}, neighbors: {nbrs}")

    if len(have) == len(net.nodes):
        mob.stop(); done = True
        print(f"\n  ✓ All nodes received file at t={loop.time:.1f}")

for t in range(5, 60, 5):
    loop.schedule(float(t), status)

mob.start('waypoint')
loop.run(until=60)

if not done:
    print(f"\n  ✗ Dissemination incomplete after 60s")

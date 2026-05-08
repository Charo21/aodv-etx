"""Spray and Wait routing over a mobile DTN using continuous mobility model."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pywisim import EventLoop, Node, WirelessNetwork
from mobility import MobilityManager

class SprayAndWaitNode(Node):
    def __init__(self, nid):
        super().__init__(nid)
        self.buffer = set()                    # message IDs this node carries
        self.copies = {}                       # remaining spray copies per message
        self.dest = {}                         # destination node for each message
        self.last_exchange = {}                # {neighbor: time} - avoid repeated exchanges

    def inject(self, mid, dst, k=8):
        self.buffer.add(mid)
        self.copies[mid] = k
        self.dest[mid] = dst
        self.net.log(f"{self.nid}: originated '{mid}' -> {dst} with {k} copies")

    def on_receive(self, msg, sender):
        if msg[0] == 'SUMMARY':
            _, remote_msgs = msg
            # spray phase: distribute copies
            for mid in sorted(self.buffer):
                if mid in remote_msgs:
                    continue

                dst = self.dest[mid]
                if self.nid == dst:            # destination does not forward
                    continue

                if sender == dst:              # direct delivery to destination
                    self.unicast(sender, ('DATA', mid, self.copies[mid], dst))
                elif self.copies[mid] > 1:     # spray: give half copies
                    k = self.copies[mid] // 2
                    if k > 0:
                        self.copies[mid] -= k
                        self.unicast(sender, ('DATA', mid, k, dst))

        elif msg[0] == 'DATA':
            mid, k, dst = msg[1], msg[2], msg[3]
            if mid in self.buffer:
                return
            self.buffer.add(mid)
            self.copies[mid] = k
            self.dest[mid] = dst
            self.net.log(f"  {self.nid} got '{mid}' from {sender} (copies={k}, target={dst})")
            if self.nid == dst:
                self.net.log(f"*** {self.nid} received destination file '{mid}' ***")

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
    net.add_node(SprayAndWaitNode(nid), x, y)

# mobility: random waypoint model
mob = MobilityManager(net, interval=0.5, speed=1.0, bounds=(20, 20))

# A sends to H with k=8 spray copies at t=0.1
k = 8
loop.schedule(0.1, net.nodes['A'].inject, 'file.pdf', 'H', k)

# periodic exchange attempts - each node tries to exchange with neighbors
def periodic_exchange():
    for node in net.nodes.values():
        node.exchange_with_neighbors()
    loop.schedule(0.5, periodic_exchange)

loop.schedule(0.5, periodic_exchange)

# periodic status checks
delivered = False
def status():
    global delivered
    if delivered: return

    have = sorted(n for n in net.nodes if net.nodes[n].buffer)
    total_copies = sum(net.nodes[n].copies.get('file.pdf', 0) for n in net.nodes if 'file.pdf' in net.nodes[n].buffer)

    print(f"\n  Status (t={loop.time:.1f}): {len(have)}/{len(net.nodes)} nodes have file: {have}, total copies: {total_copies}")

    # show position and copy info
    for nid in 'ABCDEFGH':
        pos = tuple(round(c, 1) for c in net.pos[nid])
        nbrs = net.neighbors(nid)
        node = net.nodes[nid]
        copies_str = f", copies: {node.copies.get('file.pdf', 0)}" if 'file.pdf' in node.buffer else ""
        print(f"    {nid} at {pos}, neighbors: {nbrs}{copies_str}")

    if 'H' in have:
        mob.stop()
        delivered = True
        print(f"\n  ✓ Destination H received file at t={loop.time:.1f}")

for t in range(5, 60, 1):
    loop.schedule(float(t), status)

mob.start('waypoint')
loop.run(until=60)

if not delivered:
    print(f"\n  ✗ Destination H did not receive file after 60s")

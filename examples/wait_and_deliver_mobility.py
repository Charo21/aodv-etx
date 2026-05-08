"""Wait-and-Deliver routing: nodes only deliver to destination, no forwarding."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pywisim import EventLoop, Node, WirelessNetwork
from mobility import MobilityManager

class WaitAndDeliverNode(Node):
    def __init__(self, nid):
        super().__init__(nid)
        self.buffer = {}                       # {mid: dest} - messages waiting for delivery

    def inject(self, mid, dest):
        self.buffer[mid] = dest
        self.net.log(f"{self.nid}: originated '{mid}' for {dest}")

    def on_receive(self, msg, sender):
        if msg[0] == 'DATA':
            _, mid, dest = msg
            if dest == self.nid:
                self.net.log(f"  {self.nid} received '{mid}' from {sender}")
            # else: drop - not the destination

    def try_deliver(self):
        """Try to deliver messages to neighbors if destination is in range."""
        neighbors = self.net.neighbors(self.nid)

        delivered = []
        for mid, dest in self.buffer.items():
            if dest in neighbors:
                self.unicast(dest, ('DATA', mid, dest))
                delivered.append(mid)
                self.net.log(f"{self.nid} delivered '{mid}' to {dest}")

        # remove delivered messages
        for mid in delivered:
            del self.buffer[mid]

# --- setup: 8 nodes in 20x20 area ---
loop = EventLoop()
net = WirelessNetwork(loop, tx_range=3.0, tx_time=0.01, loss=0.0, seed=42, verbose=False)

# initialize nodes at random positions
import random
random.seed(42)
for nid in 'ABCDEFGH':
    x, y = random.uniform(0, 20), random.uniform(0, 20)
    net.add_node(WaitAndDeliverNode(nid), x, y)

# mobility: random waypoint model
mob = MobilityManager(net, interval=0.5, speed=1.0, bounds=(20, 20))

# A sends to H at t=0.1
loop.schedule(0.1, net.nodes['A'].inject, 'msg1.txt', 'H')

# periodic delivery attempts
def periodic_delivery():
    for node in net.nodes.values():
        node.try_deliver()
    loop.schedule(0.5, periodic_delivery)

loop.schedule(0.5, periodic_delivery)

# periodic status checks
delivered = False
def status():
    global delivered
    if delivered: return

    pending = sum(len(n.buffer) for n in net.nodes.values())
    print(f"\n  Status (t={loop.time:.1f}): pending messages: {pending}")

    # show buffer status
    for nid in 'ABCDEFGH':
        pos = tuple(round(c, 1) for c in net.pos[nid])
        nbrs = net.neighbors(nid)
        buf = net.nodes[nid].buffer
        buf_str = f", buffer: {buf}" if buf else ""
        print(f"    {nid} at {pos}, neighbors: {nbrs}{buf_str}")

    if pending == 0:
        mob.stop()
        delivered = True
        print(f"\n  ✓ Message delivered at t={loop.time:.1f}")

for t in range(5, 60, 1):
    loop.schedule(float(t), status)

mob.start('waypoint')
loop.run(until=60)

if not delivered:
    print(f"\n  ✗ Message not delivered after 60s")

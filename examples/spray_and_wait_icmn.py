"""Spray and Wait over an intermittently connected mobile network (DTN)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pywisim import EventLoop, Node, WirelessNetwork
from encounter import EncounterManager

class SprayNode(Node):
    def __init__(self, nid):
        super().__init__(nid)
        self.buffer = set()                    # message IDs this node carries
        self.copies = {}                       # remaining spray copies per message
        self.dest = {}                         # destination node for each message

    def inject(self, mid, dst, k=8):
        self.buffer.add(mid)
        self.copies[mid] = k
        self.dest[mid] = dst
        self.net.log(f"{self.nid}: originated '{mid}' -> {dst} with {k} copies")

    def on_receive(self, msg, sender):
        if msg[0] == 'ENCOUNTER':
            for mid in sorted(self.buffer):
                dst = self.dest[mid]
                if self.nid == dst:                  # destination does not forward
                    continue
                if sender == dst:                    # direct delivery to destination
                    self.unicast(sender, ('DATA', mid, self.copies[mid], dst))
                elif self.copies[mid] > 1:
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

# --- setup: 8 nodes, lossless encounters ---
loop = EventLoop()
net = WirelessNetwork(loop, loss=0.0, tx_time=0.01, verbose=True, seed=1)
for nid in 'ABCDEFGH':
    net.add_node(SprayNode(nid), 0, 0)

enc = EncounterManager(net, rate=1.5, duration=1.0)

# A sends a file to H with k=8 spray copies
k = 8
loop.schedule(0.1, net.nodes['A'].inject, 'file.pdf', 'H', k)
enc.start()

# stop once the destination receives the file
finished = False

def status():
    global finished
    if finished:
        return
    have = sorted(n for n in net.nodes if net.nodes[n].buffer)
    print(f"\n  Status (t={loop.time:.1f}): {len(have)}/{len(net.nodes)} nodes have file: {have}\n")
    if 'H' in have:
        enc.stop(); finished = True

for t in range(2, 30, 2):
    loop.schedule(float(t), status)

loop.run(until=30)

"""Direction-Aware Spray and Wait: spray to nodes moving toward destination."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pywisim import EventLoop, Node, WirelessNetwork
from mobility import MobilityManager
import math

class DirectionAwareNode(Node):
    def __init__(self, nid):
        super().__init__(nid)
        self.buffer = set()                    # message IDs this node carries
        self.copies = {}                       # remaining spray copies per message
        self.dest = {}                         # destination node for each message
        self.last_exchange = {}                # {neighbor: time} - avoid repeated exchanges
        self.position_history = []             # [(time, x, y), ...]

    def inject(self, mid, dst, k=8):
        self.buffer.add(mid)
        self.copies[mid] = k
        self.dest[mid] = dst
        self.net.log(f"{self.nid}: originated '{mid}' -> {dst} with {k} copies")

    def update_position_history(self):
        """Record current position for velocity calculation."""
        t = self.net.loop.time
        x, y = self.net.pos[self.nid]
        self.position_history.append((t, x, y))
        # keep only recent history
        if len(self.position_history) > 10:
            self.position_history.pop(0)

    def get_velocity(self):
        """Calculate current velocity vector (vx, vy)."""
        if len(self.position_history) < 2:
            return (0, 0)

        t1, x1, y1 = self.position_history[-2]
        t2, x2, y2 = self.position_history[-1]
        dt = t2 - t1

        if dt == 0:
            return (0, 0)

        vx = (x2 - x1) / dt
        vy = (y2 - y1) / dt
        return (vx, vy)

    def predict_future_position(self, delta_t):
        """Predict position after delta_t seconds using linear extrapolation."""
        if len(self.position_history) < 1:
            return self.net.pos[self.nid]

        vx, vy = self.get_velocity()
        t, x, y = self.position_history[-1]

        future_x = x + vx * delta_t
        future_y = y + vy * delta_t
        return (future_x, future_y)

    def moving_toward(self, target_nid, time_window=3.0):
        """Check if this node is moving toward target node.

        Returns a score: positive if moving toward, negative if moving away.
        Higher score = better candidate for forwarding.
        """
        if len(self.position_history) < 2:
            return 0  # no velocity info, neutral score

        # current distance to target
        my_pos = self.net.pos[self.nid]
        target_pos = self.net.pos[target_nid]
        current_dist = math.hypot(my_pos[0] - target_pos[0],
                                   my_pos[1] - target_pos[1])

        # predicted future distance
        my_future = self.predict_future_position(time_window)
        target_future = self.net.nodes[target_nid].predict_future_position(time_window)
        future_dist = math.hypot(my_future[0] - target_future[0],
                                  my_future[1] - target_future[1])

        # score: how much closer we'll be (positive = approaching)
        approach_score = current_dist - future_dist
        return approach_score

    def on_receive(self, msg, sender):
        if msg[0] == 'SUMMARY':
            _, remote_msgs = msg
            # spray phase: distribute copies intelligently
            for mid in sorted(self.buffer):
                if mid in remote_msgs:
                    continue

                dst = self.dest[mid]
                if self.nid == dst:            # destination does not forward
                    continue

                if sender == dst:              # direct delivery to destination
                    self.unicast(sender, ('DATA', mid, self.copies[mid], dst))
                elif self.copies[mid] > 1:     # spray: check if sender is moving toward dest
                    sender_node = self.net.nodes[sender]
                    approach_score = sender_node.moving_toward(dst)

                    # only spray to nodes moving toward destination (or neutral)
                    if approach_score >= -0.5:  # threshold: allow slightly negative
                        k = self.copies[mid] // 2
                        if k > 0:
                            self.copies[mid] -= k
                            self.unicast(sender, ('DATA', mid, k, dst))
                            self.net.log(f"  {self.nid} sprays to {sender} (approach_score={approach_score:.2f})")
                    else:
                        self.net.log(f"  {self.nid} skips {sender} (moving away, score={approach_score:.2f})")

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
    net.add_node(DirectionAwareNode(nid), x, y)

# mobility: random waypoint model
mob = MobilityManager(net, interval=0.5, speed=1.0, bounds=(20, 20))

# A sends to H with k=8 spray copies at t=0.1
k = 8
loop.schedule(0.1, net.nodes['A'].inject, 'file.pdf', 'H', k)

# periodic position tracking
def track_positions():
    for node in net.nodes.values():
        node.update_position_history()
    loop.schedule(0.5, track_positions)

loop.schedule(0.5, track_positions)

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

    # show position, velocity, and direction info
    for nid in 'ABCDEFGH':
        pos = tuple(round(c, 1) for c in net.pos[nid])
        nbrs = net.neighbors(nid)
        node = net.nodes[nid]

        vx, vy = node.get_velocity()
        speed = math.hypot(vx, vy)

        copies_str = f", copies: {node.copies.get('file.pdf', 0)}" if 'file.pdf' in node.buffer else ""
        vel_str = f", vel: ({vx:.1f},{vy:.1f}), speed: {speed:.1f}"

        # show approach score to H if carrying message
        approach_str = ""
        if 'file.pdf' in node.buffer and nid != 'H':
            score = node.moving_toward('H')
            approach_str = f", toward_H: {score:.2f}"

        print(f"    {nid} at {pos}, neighbors: {nbrs}{copies_str}{vel_str}{approach_str}")

    if 'H' in have:
        mob.stop()
        delivered = True
        print(f"\n  ✓ Destination H received file at t={loop.time:.1f}")

for t in range(5, 60, 5):
    loop.schedule(float(t), status)

mob.start('waypoint')
loop.run(until=60)

if not delivered:
    print(f"\n  ✗ Destination H did not receive file after 60s")

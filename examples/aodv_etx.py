"""AODV-ETX reactive routing protocol with ETX-based route selection."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pywisim import EventLoop, Node, WirelessNetwork
import math

class AODVETXNode(Node):
    def __init__(self, nid):
        super().__init__(nid)
        self.seq = 0
        self.routes = {}        # dest -> (next_hop, seq, etx)
        self.seen_rreqs = set()
        # Statistics
        self.data_sent = 0
        self.data_received = 0
        self.data_forwarded = 0

    def _get_link_etx(self, neighbor):
        """Calculate ETX for a link using pywisim's distance-based delivery probability.

        ETX = 1 / success_probability
        success_probability = (1-loss) / (1 + exp(4/R * (d - 2*R)))

        This matches the sigmoidal model in pywisim.py line 47.
        """
        d = self.net.dist(self.nid, neighbor)
        R = self.net.R
        loss = self.net.loss

        # Calculate success probability using pywisim's sigmoidal model
        if not loss:
            # No loss model: binary cutoff at R
            success_prob = 1.0 if d <= R else 0.0
        else:
            # Sigmoidal distance-dependent delivery probability
            success_prob = (1 - loss) / (1 + math.exp(4 / R * (d - 2 * R)))

        # Avoid division by zero
        if success_prob < 0.01:
            success_prob = 0.01

        etx = 1.0 / success_prob
        return etx

    def on_receive(self, msg, sender):
        if msg[0] == 'RREQ':
            _, orig, dest, seq, rid, path_etx = msg

            # Add ETX of incoming link
            link_etx = self._get_link_etx(sender)
            new_path_etx = path_etx + link_etx

            # Check if this route to originator is better
            old_route = self.routes.get(orig)
            route_improved = (old_route is None or
                            seq > old_route[1] or
                            (seq == old_route[1] and new_path_etx < old_route[2]))

            # Update route to originator if improved
            if route_improved:
                self._update(orig, sender, seq, new_path_etx)

            # Check if we've already processed this RREQ
            key = (orig, dest, seq, rid)
            already_seen = key in self.seen_rreqs

            # Skip if already seen and no improvement
            if already_seen and not route_improved:
                return

            self.seen_rreqs.add(key)

            if dest == self.nid:
                self.seq = max(self.seq, seq) + 1
                # Send RREP if first time or route improved
                if not already_seen or route_improved:
                    self._rrep(dest, orig)
            elif dest in self.routes:
                self._rrep(dest, orig)
            else:
                # Only broadcast if first time seeing this RREQ
                if not already_seen:
                    self.broadcast(('RREQ', orig, dest, seq, rid, new_path_etx))

        elif msg[0] == 'RREP':
            _, dest, dseq, orig, path_etx = msg

            # Add ETX of incoming link
            link_etx = self._get_link_etx(sender)
            new_path_etx = path_etx + link_etx

            self._update(dest, sender, dseq, new_path_etx)

            if orig == self.nid:
                self.net.log(f"{self.nid}: route to {dest} via {self.routes[dest][0]}, ETX={new_path_etx:.2f}")
            elif orig in self.routes:
                self.unicast(self.routes[orig][0], ('RREP', dest, dseq, orig, new_path_etx))

        elif msg[0] == 'DATA':
            _, orig, dest, pkt_id = msg
            if dest == self.nid:
                self.data_received += 1
            elif dest in self.routes:
                self.data_forwarded += 1
                self.unicast(self.routes[dest][0], msg)

    def _update(self, dest, via, seq, etx):
        """Update routing table based on sequence number and ETX"""
        cur = self.routes.get(dest)
        # Update if: no route exists, newer sequence, or same sequence but better ETX
        if not cur or seq > cur[1] or (seq == cur[1] and etx < cur[2]):
            self.routes[dest] = (via, seq, etx)

    def _rrep(self, dest, orig):
        if orig in self.routes:
            self.unicast(self.routes[orig][0], ('RREP', dest, self.seq, orig, 0))

    def discover(self, dest):
        self.seq += 1
        self.seen_rreqs.add((self.nid, dest, self.seq, self.seq))
        self.net.log(f"{self.nid}: route discovery -> {dest}")
        self.broadcast(('RREQ', self.nid, dest, self.seq, self.seq, 0))

    def send_data(self, dest, pkt_id):
        """Send a data packet to destination"""
        if dest in self.routes:
            self.data_sent += 1
            self.unicast(self.routes[dest][0], ('DATA', self.nid, dest, pkt_id))
        else:
            self.net.log(f"{self.nid}: No route to {dest}")

    def get_path(self, dest):
        """Extract the path to destination"""
        path = [self.nid]
        current = self.nid
        visited = set()
        while current != dest and current in self.net.nodes:
            if current in visited:
                return None  # Loop detected
            visited.add(current)
            node = self.net.nodes[current]
            if dest not in node.routes:
                return None
            next_hop = node.routes[dest][0]
            path.append(next_hop)
            current = next_hop
        return path if current == dest else None

if __name__ == '__main__':
    # --- network: line topology A--B--C--D--E ---
    loop = EventLoop()
    net = WirelessNetwork(loop, tx_range=1.5, tx_time=0.8, seed=7, verbose=True, loss_allowed=False)
    for nid, x, y in [('A',0,0), ('B',2,0), ('C',4,0)]:
        net.add_node(AODVETXNode(nid), x, y)

    print("Topology:", {n: net.neighbors(n) for n in net.nodes})
    loop.schedule(1.0, net.nodes['A'].discover, 'C')
    loop.run(until=25)

    print("\nRoute tables (ETX-based):")
    for nid in sorted(net.nodes):
        r = net.nodes[nid].routes
        print(f"  {nid}: " + (", ".join(f"{d}->via {v[0]} (ETX={v[2]:.2f})" for d, v in sorted(r.items())) or "(empty)"))

    print("\nLink ETX values (based on distance):")
    for nid in sorted(net.nodes):
        node = net.nodes[nid]
        neighbors = net.neighbors(nid)
        if neighbors:
            print(f"  {nid}:")
            for neighbor in sorted(neighbors):
                d = net.dist(nid, neighbor)
                etx = node._get_link_etx(neighbor)
                # Calculate success probability for display
                if net.loss:
                    success_prob = (1 - net.loss) / (1 + math.exp(4 / net.R * (d - 2 * net.R)))
                else:
                    success_prob = 1.0 if d <= net.R else 0.0
                print(f"    -> {neighbor}: dist={d:.2f}, success_prob={success_prob:.2%}, ETX={etx:.2f}")

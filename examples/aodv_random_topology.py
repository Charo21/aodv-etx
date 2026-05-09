"""Evaluation framework with randomly distributed nodes."""
import io
import random
import sys
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pywisim import EventLoop, WirelessNetwork
from aodv import AODVNode
from aodv_etx import AODVETXNode


# ============================================================================
# Random Topology Generator
# ============================================================================
def create_random_topology(net, node_class, num_nodes, area_size=10.0, seed=None):
    """Create a network with randomly distributed nodes.

    Args:
        net: WirelessNetwork instance
        node_class: Node class to instantiate (AODVNode or AODVETXNode)
        num_nodes: Number of nodes to create
        area_size: Size of the square area (area_size x area_size)
        seed: Random seed for reproducibility

    Returns:
        List of node IDs
    """
    if seed is not None:
        random.seed(seed)

    node_ids = []
    for i in range(num_nodes):
        nid = chr(65 + i) if i < 26 else f"N{i}"  # A-Z, then N26, N27, ...
        x = random.uniform(0, area_size)
        y = random.uniform(0, area_size)
        net.add_node(node_class(nid), x, y)
        node_ids.append(nid)

    return node_ids


# ============================================================================
# Evaluation Framework
# ============================================================================
def evaluate_protocol(protocol_name, node_class, num_nodes=10, num_packets=50,
                     area_size=10.0, tx_range=3.0, seed=42, verbose=True):
    """Run evaluation for a given protocol with random topology.

    Args:
        protocol_name: Name of the protocol
        node_class: Node class to use
        num_nodes: Number of nodes in the network
        num_packets: Number of data packets to send
        area_size: Size of the deployment area
        tx_range: Transmission range
        seed: Random seed for reproducibility
        verbose: Whether to print run details
    """
    if verbose:
        print(f"\n{'='*70}")
        print(f"Evaluating {protocol_name}")
        print(f"{'='*70}")

    loop = EventLoop()
    net = WirelessNetwork(loop, tx_range=tx_range, loss=0.02, tx_time=0.8,
                         seed=seed, verbose=False, loss_allowed=False)

    node_ids = create_random_topology(net, node_class, num_nodes, area_size, seed)

    if verbose:
        print(f"\nTopology: {num_nodes} nodes randomly distributed in {area_size}x{area_size} area")
        print(f"Transmission range: {tx_range}")
        print(f"\nNode positions:")
        for nid in node_ids:
            x, y = net.pos[nid]
            neighbors = net.neighbors(nid)
            print(f"  {nid}: ({x:.2f}, {y:.2f}) - neighbors: {neighbors}")

    src = node_ids[0]
    dst = node_ids[-1]

    if verbose:
        print(f"\n[Step 1] Route Discovery {src} -> {dst}")
    loop.schedule(1.0, net.nodes[src].discover, dst)
    loop.run(until=10)

    path = net.nodes[src].get_path(dst)
    if path:
        if verbose:
            print(f"Discovered path: {' -> '.join(path)}")

        total_hops = len(path) - 1
        total_distance = sum(net.dist(path[i], path[i+1]) for i in range(len(path)-1))

        if hasattr(net.nodes[src], '_get_link_etx'):
            path_etx = sum(net.nodes[path[i]]._get_link_etx(path[i+1]) for i in range(len(path)-1))
            if verbose:
                print(f"Path metrics: {total_hops} hops, distance={total_distance:.2f}, ETX={path_etx:.2f}")
        else:
            if verbose:
                print(f"Path metrics: {total_hops} hops, distance={total_distance:.2f}")
    else:
        if verbose:
            print(f"No path found from {src} to {dst}!")
            print("Network may be disconnected. Try:")
            print(f"  - Increasing tx_range (current: {tx_range})")
            print(f"  - Reducing area_size (current: {area_size})")
            print(f"  - Using different seed")
        return None

    net.set_loss_allowed(True)
    if verbose:
        print(f"\n[Step 2] Sending {num_packets} data packets {src} -> {dst}")
    for i in range(num_packets):
        loop.schedule(15.0 + i * 0.5, net.nodes[src].send_data, dst, i)

    loop.run(until=15.0 + num_packets * 0.5 + 20)

    sent = net.nodes[src].data_sent
    received = net.nodes[dst].data_received
    delivery_ratio = (received / sent * 100) if sent > 0 else 0

    if verbose:
        print(f"\n[Step 3] Results:")
        print(f"  Packets sent: {sent}")
        print(f"  Packets received: {received}")
        print(f"  Delivery ratio: {delivery_ratio:.2f}%")
        print(f"\n[Step 4] Forwarding statistics:")
        for nid in sorted(net.nodes):
            node = net.nodes[nid]
            if node.data_forwarded > 0:
                print(f"  {nid}: forwarded {node.data_forwarded} packets")

    return {
        'protocol': protocol_name,
        'num_nodes': num_nodes,
        'path': path,
        'hops': len(path) - 1 if path else 0,
        'distance': sum(net.dist(path[i], path[i+1]) for i in range(len(path)-1)) if path else 0,
        'sent': sent,
        'received': received,
        'delivery_ratio': delivery_ratio
    }


def run_batch_evaluations(output_path="examples/aodv_random_evaluation.log"):
    seeds = [42 + i * 100 for i in range(10)]
    node_counts = [10, 15, 30, 50]
    rows = []

    for num_nodes in node_counts:
        for seed in seeds:
            with redirect_stdout(io.StringIO()):
                result_aodv = evaluate_protocol(
                    "AODV (Hop-count)",
                    AODVNode,
                    num_nodes=num_nodes,
                    num_packets=50,
                    area_size=10.0,
                    tx_range=3.0,
                    seed=seed,
                    verbose=False,
                )
                result_etx = evaluate_protocol(
                    "AODV-ETX (Link quality)",
                    AODVETXNode,
                    num_nodes=num_nodes,
                    num_packets=50,
                    area_size=10.0,
                    tx_range=3.0,
                    seed=seed,
                    verbose=False,
                )
            if result_aodv is None or result_etx is None:
                continue
            rows.append((num_nodes, seed, result_aodv["delivery_ratio"] / 100, result_etx["delivery_ratio"] / 100))

    output_file = Path(output_path)
    with output_file.open("w", encoding="utf-8") as f:
        f.write("node seed AODV ETX\n")
        for num_nodes, seed, aodv_ratio, etx_ratio in rows:
            f.write(f"{num_nodes} {seed} {aodv_ratio:.2f} {etx_ratio:.2f}\n")

    print(f"Wrote {len(rows)} rows to {output_file}")
    return rows


# ============================================================================
# Main Evaluation
# ============================================================================
if __name__ == '__main__':
    run_batch_evaluations()

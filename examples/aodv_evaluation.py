"""Evaluation framework comparing AODV vs AODV-ETX delivery performance."""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from pywisim import EventLoop, WirelessNetwork
from aodv import AODVNode
from aodv_etx import AODVETXNode

LOG_PATH = Path(__file__).resolve().with_name("aodv_evaluation.log")


def evaluate_protocol(protocol_name, node_class, seed, num_packets=50, verbose=False):
    loop = EventLoop()
    net = WirelessNetwork(loop, tx_range=1.5, loss=0.02, tx_time=0.8, seed=seed, verbose=False, loss_allowed=False)

    for nid, x, y in [('A', 0, 0), ('B', 2, 0), ('C', 4, 0)]:
        net.add_node(node_class(nid), x, y)

    if verbose:
        print(f"\n{'=' * 70}")
        print(f"Evaluating {protocol_name}")
        print(f"{'=' * 70}")
        print("\nTopology: Line A--B--C")
        print(f"Neighbors: {', '.join(f'{n}:{net.neighbors(n)}' for n in sorted(net.nodes))}")
        print("\n[Step 1] Route Discovery A -> C")

    loop.schedule(1.0, net.nodes['A'].discover, 'C')
    loop.run(until=10)

    path = net.nodes['A'].get_path('C')
    if not path:
        return None

    if verbose:
        total_hops = len(path) - 1
        total_distance = sum(net.dist(path[i], path[i + 1]) for i in range(len(path) - 1))
        print(f"Discovered path: {' -> '.join(path)}")
        if hasattr(net.nodes['A'], '_get_link_etx'):
            path_etx = sum(net.nodes[path[i]]._get_link_etx(path[i + 1]) for i in range(len(path) - 1))
            print(f"Path metrics: {total_hops} hops, distance={total_distance:.2f}, ETX={path_etx:.2f}")
        else:
            print(f"Path metrics: {total_hops} hops, distance={total_distance:.2f}")
    else:
        total_hops = len(path) - 1
        total_distance = sum(net.dist(path[i], path[i + 1]) for i in range(len(path) - 1))

    net.set_loss_allowed(True)

    if verbose:
        print(f"\n[Step 2] Sending {num_packets} data packets A -> C")

    for i in range(num_packets):
        loop.schedule(15.0 + i * 0.5, net.nodes['A'].send_data, 'C', i)

    loop.run(until=15.0 + num_packets * 0.5 + 20)

    sent = net.nodes['A'].data_sent
    received = net.nodes['C'].data_received
    delivery_ratio = (received / sent * 100) if sent > 0 else 0

    if verbose:
        print("\n[Step 3] Results:")
        print(f"  Packets sent: {sent}")
        print(f"  Packets received: {received}")
        print(f"  Delivery ratio: {delivery_ratio:.2f}%")
        print("\n[Step 4] Forwarding statistics:")
        for nid in sorted(net.nodes):
            node = net.nodes[nid]
            if node.data_forwarded > 0:
                print(f"  {nid}: forwarded {node.data_forwarded} packets")

    return {
        'protocol': protocol_name,
        'path': path,
        'hops': total_hops,
        'distance': total_distance,
        'sent': sent,
        'received': received,
        'delivery_ratio': delivery_ratio,
        'seed': seed,
    }


if __name__ == '__main__':
    rng = random.SystemRandom()
    seeds = [42 + i * 100 for i in range(10)]

    with LOG_PATH.open('w', encoding='utf-8') as log_file:
        for seed in seeds:
            result_aodv = evaluate_protocol("AODV (Hop-count)", AODVNode, seed=seed, num_packets=50, verbose=False)
            result_etx = evaluate_protocol("AODV-ETX (Link quality)", AODVETXNode, seed=seed, num_packets=50, verbose=False)

            aodv_value = f"{result_aodv['delivery_ratio']:.2f}" if result_aodv is not None else "0.00"
            etx_value = f"{result_etx['delivery_ratio']:.2f}" if result_etx is not None else "0.00"
            log_file.write(f"{aodv_value}, {etx_value}\n")

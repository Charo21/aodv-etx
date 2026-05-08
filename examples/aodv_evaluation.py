"""Evaluation framework comparing AODV vs AODV-ETX delivery performance."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pywisim import EventLoop, WirelessNetwork
from aodv import AODVNode
from aodv_etx import AODVETXNode


# ============================================================================
# Evaluation Framework
# ============================================================================
def evaluate_protocol(protocol_name, node_class, num_packets=50):
    """Run evaluation for a given protocol"""
    print(f"\n{'='*70}")
    print(f"Evaluating {protocol_name}")
    print(f"{'='*70}")

    loop = EventLoop()
    net = WirelessNetwork(loop, tx_range=1.5, loss=0.02, tx_time=0.8, seed=7, verbose=False, loss_allowed=False)

    # Create line topology: A--B--C--D--E
    for nid, x, y in [('A',0,0), ('B',2,0), ('C',4,0)]:
        net.add_node(node_class(nid), x, y)

    print(f"\nTopology: Line A--B--C")
    print(f"Neighbors: {', '.join(f'{n}:{net.neighbors(n)}' for n in sorted(net.nodes))}")

    # Step 1: Route discovery
    print(f"\n[Step 1] Route Discovery A -> C")
    loop.schedule(1.0, net.nodes['A'].discover, 'C')
    loop.run(until=10)

    # Step 2: Extract path
    path = net.nodes['A'].get_path('C')
    if path:
        print(f"Discovered path: {' -> '.join(path)}")

        # Calculate path metrics
        total_hops = len(path) - 1
        total_distance = sum(net.dist(path[i], path[i+1]) for i in range(len(path)-1))

        if hasattr(net.nodes['A'], '_get_link_etx'):
            # ETX-based protocol
            path_etx = sum(net.nodes[path[i]]._get_link_etx(path[i+1]) for i in range(len(path)-1))
            path_metric = net.nodes['A'].routes['C'][2]
            print(f"Path metrics: {total_hops} hops, distance={total_distance:.2f}, ETX={path_etx:.2f}")
        else:
            # Hop-based protocol
            path_metric = net.nodes['A'].routes['C'][2]
            print(f"Path metrics: {total_hops} hops, distance={total_distance:.2f}")
    else:
        print("No path found!")
        return None

    # Step 3: Send data packets
    net.set_loss_allowed(True)  # Enable loss for data transmission
    print(f"\n[Step 2] Sending {num_packets} data packets A -> C")
    for i in range(num_packets):
        loop.schedule(15.0 + i * 0.5, net.nodes['A'].send_data, 'C', i)

    loop.run(until=15.0 + num_packets * 0.5 + 20)

    # Step 4: Calculate delivery ratio
    sent = net.nodes['A'].data_sent
    received = net.nodes['C'].data_received
    delivery_ratio = (received / sent * 100) if sent > 0 else 0

    print(f"\n[Step 3] Results:")
    print(f"  Packets sent: {sent}")
    print(f"  Packets received: {received}")
    print(f"  Delivery ratio: {delivery_ratio:.2f}%")

    # Show forwarding statistics
    print(f"\n[Step 4] Forwarding statistics:")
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
        'delivery_ratio': delivery_ratio
    }


# ============================================================================
# Main Evaluation
# ============================================================================
if __name__ == '__main__':
    results = []

    # Evaluate AODV
    result_aodv = evaluate_protocol("AODV (Hop-count)", AODVNode, num_packets=50)
    if result_aodv:
        results.append(result_aodv)

    # Evaluate AODV-ETX
    result_etx = evaluate_protocol("AODV-ETX (Link quality)", AODVETXNode, num_packets=50)
    if result_etx:
        results.append(result_etx)

    # Comparison summary
    print(f"\n{'='*70}")
    print("COMPARISON SUMMARY")
    print(f"{'='*70}")
    print(f"{'Protocol':<25} {'Path':<15} {'Hops':<6} {'Dist':<8} {'Delivery':<10}")
    print(f"{'-'*70}")
    for r in results:
        path_str = '->'.join(r['path'])
        print(f"{r['protocol']:<25} {path_str:<15} {r['hops']:<6} {r['distance']:<8.2f} {r['delivery_ratio']:<10.2f}%")

    if len(results) == 2:
        improvement = results[1]['delivery_ratio'] - results[0]['delivery_ratio']
        print(f"\nDelivery ratio improvement: {improvement:+.2f}%")

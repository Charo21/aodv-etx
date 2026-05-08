"""Evaluation framework comparing AODV vs AODV-ETX in mobile scenarios."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pywisim import EventLoop, WirelessNetwork
from mobility import MobilityManager
from aodv import AODVNode
from aodv_etx import AODVETXNode
import random


# ============================================================================
# Evaluation Framework
# ============================================================================
def evaluate_mobile_protocol(protocol_name, node_class, num_packets=100,
                             mobility_model='waypoint', speed=1.0,
                             area_size=20, num_nodes=10, seed=42):
    """Run mobile evaluation for a given protocol"""
    print(f"\n{'='*70}")
    print(f"Evaluating {protocol_name} with Mobility")
    print(f"{'='*70}")
    print(f"Mobility: {mobility_model}, Speed: {speed} m/s, Area: {area_size}x{area_size}m")
    print(f"Nodes: {num_nodes}, Packets: {num_packets}")

    loop = EventLoop()
    net = WirelessNetwork(loop, tx_range=3.0, loss=0.02, tx_time=0.1,
                         seed=seed, verbose=False, loss_allowed=True)

    # Create nodes at random positions
    random.seed(seed)
    node_ids = [chr(65 + i) for i in range(num_nodes)]  # A, B, C, ...
    for nid in node_ids:
        x = random.uniform(0, area_size)
        y = random.uniform(0, area_size)
        net.add_node(node_class(nid), x, y)

    print(f"\nInitial positions:")
    for nid in node_ids[:5]:  # Show first 5
        pos = net.pos[nid]
        print(f"  {nid}: ({pos[0]:.1f}, {pos[1]:.1f})")
    if num_nodes > 5:
        print(f"  ... and {num_nodes - 5} more nodes")

    # Setup mobility
    mob = MobilityManager(net, interval=0.5, speed=speed, bounds=(area_size, area_size))
    mob.start(mobility_model)

    # Source and destination
    src, dst = node_ids[0], node_ids[-1]
    print(f"\nCommunication: {src} -> {dst}")

    # Initial route discovery
    print(f"\n[Phase 1] Initial route discovery")
    loop.schedule(1.0, net.nodes[src].discover, dst)
    loop.run(until=5)

    # Check if route was found
    if dst in net.nodes[src].routes:
        path = net.nodes[src].get_path(dst)
        if path:
            print(f"Initial path: {' -> '.join(path)}")
    else:
        print("No initial route found")

    # Send data packets periodically
    print(f"\n[Phase 2] Sending {num_packets} packets over mobile network")
    packet_interval = 0.5  # Send one packet every 0.5s
    for i in range(num_packets):
        loop.schedule(10.0 + i * packet_interval, net.nodes[src].send_data, dst, i)

    # Periodic status updates
    def status_update():
        if loop.time < 10.0 + num_packets * packet_interval + 10:
            sent = net.nodes[src].data_sent
            received = net.nodes[dst].data_received
            ratio = (received / sent * 100) if sent > 0 else 0
            print(f"  t={loop.time:.1f}s: sent={sent}, received={received}, ratio={ratio:.1f}%")
            loop.schedule(10.0, status_update)

    loop.schedule(15.0, status_update)

    # Run simulation
    sim_time = 10.0 + num_packets * packet_interval + 20
    loop.run(until=sim_time)

    # Stop mobility
    mob.stop()

    # Collect statistics
    sent = net.nodes[src].data_sent
    received = net.nodes[dst].data_received
    delivery_ratio = (received / sent * 100) if sent > 0 else 0

    print(f"\n[Phase 3] Final Results:")
    print(f"  Packets sent: {sent}")
    print(f"  Packets received: {received}")
    print(f"  Delivery ratio: {delivery_ratio:.2f}%")

    # Forwarding statistics
    total_forwarded = sum(node.data_forwarded for node in net.nodes.values())
    print(f"  Total packets forwarded: {total_forwarded}")

    # Show top forwarders
    forwarders = [(nid, node.data_forwarded) for nid, node in net.nodes.items()
                  if node.data_forwarded > 0]
    forwarders.sort(key=lambda x: x[1], reverse=True)
    if forwarders:
        print(f"  Top forwarders:")
        for nid, count in forwarders[:5]:
            print(f"    {nid}: {count} packets")

    return {
        'protocol': protocol_name,
        'sent': sent,
        'received': received,
        'delivery_ratio': delivery_ratio,
        'total_forwarded': total_forwarded,
        'mobility_model': mobility_model,
        'speed': speed
    }


# ============================================================================
# Main Evaluation
# ============================================================================
if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Evaluate AODV protocols with mobility')
    parser.add_argument('--packets', type=int, default=50, help='Number of packets to send')
    parser.add_argument('--nodes', type=int, default=50, help='Number of nodes')
    parser.add_argument('--speed', type=float, default=1.0, help='Node speed (m/s)')
    parser.add_argument('--area', type=int, default=10, help='Area size (square)')
    parser.add_argument('--model', default='waypoint', choices=['waypoint', 'walk'],
                       help='Mobility model')
    parser.add_argument('--seed', type=int, default=42, help='Random seed')

    args = parser.parse_args()

    results = []

    # Evaluate AODV
    print("\n" + "="*70)
    print("MOBILE AODV EVALUATION")
    print("="*70)
    result_aodv = evaluate_mobile_protocol(
        "AODV (Hop-count)",
        AODVNode,
        num_packets=args.packets,
        mobility_model=args.model,
        speed=args.speed,
        area_size=args.area,
        num_nodes=args.nodes,
        seed=args.seed
    )
    results.append(result_aodv)

    # Evaluate AODV-ETX
    print("\n" + "="*70)
    print("MOBILE AODV-ETX EVALUATION")
    print("="*70)
    result_etx = evaluate_mobile_protocol(
        "AODV-ETX (Link quality)",
        AODVETXNode,
        num_packets=args.packets,
        mobility_model=args.model,
        speed=args.speed,
        area_size=args.area,
        num_nodes=args.nodes,
        seed=args.seed
    )
    results.append(result_etx)

    # Comparison summary
    print(f"\n{'='*70}")
    print("COMPARISON SUMMARY")
    print(f"{'='*70}")
    print(f"Scenario: {args.nodes} nodes, {args.model} mobility, speed={args.speed}m/s")
    print(f"\n{'Protocol':<25} {'Sent':<8} {'Received':<10} {'Delivery%':<12} {'Forwarded':<10}")
    print(f"{'-'*70}")
    for r in results:
        print(f"{r['protocol']:<25} {r['sent']:<8} {r['received']:<10} "
              f"{r['delivery_ratio']:<12.2f} {r['total_forwarded']:<10}")

    if len(results) == 2:
        improvement = results[1]['delivery_ratio'] - results[0]['delivery_ratio']
        print(f"\nDelivery ratio improvement (ETX vs Hop-count): {improvement:+.2f}%")

        if improvement > 0:
            print(f"✓ AODV-ETX performs better in mobile scenario")
        elif improvement < 0:
            print(f"✗ AODV performs better in mobile scenario")
        else:
            print(f"= Both protocols perform equally")

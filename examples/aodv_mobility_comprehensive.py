"""Comprehensive evaluation of AODV vs AODV-ETX under various mobile scenarios."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pywisim import EventLoop, WirelessNetwork
from mobility import MobilityManager
from aodv import AODVNode
from aodv_etx import AODVETXNode
import random


def evaluate_protocol(protocol_name, node_class, config):
    """Run evaluation for a given protocol with specified configuration"""

    loop = EventLoop()
    net = WirelessNetwork(
        loop,
        tx_range=config['tx_range'],
        loss=config['loss'],
        tx_time=config['tx_time'],
        seed=config['seed'],
        verbose=False,
        loss_allowed=True
    )

    # Create nodes at random positions
    random.seed(config['seed'])
    node_ids = [chr(65 + i) for i in range(config['num_nodes'])]
    for nid in node_ids:
        x = random.uniform(0, config['area_size'])
        y = random.uniform(0, config['area_size'])
        net.add_node(node_class(nid), x, y)

    # Setup mobility
    mob = MobilityManager(
        net,
        interval=config['mobility_interval'],
        speed=config['speed'],
        bounds=(config['area_size'], config['area_size'])
    )
    mob.start(config['mobility_model'])

    # Source and destination - choose nodes that are far apart
    src, dst = node_ids[0], node_ids[-1]

    # Initial route discovery
    loop.schedule(1.0, net.nodes[src].discover, dst)
    loop.run(until=5)

    # Send data packets
    packet_interval = config['packet_interval']
    num_packets = config['num_packets']
    for i in range(num_packets):
        loop.schedule(10.0 + i * packet_interval, net.nodes[src].send_data, dst, i)

    # Run simulation
    sim_time = 10.0 + num_packets * packet_interval + 20
    loop.run(until=sim_time)

    mob.stop()

    # Collect statistics
    src_node = net.nodes[src]
    dst_node = net.nodes[dst]

    sent = src_node.data_sent
    received = dst_node.data_received
    delivery_ratio = (received / sent * 100) if sent > 0 else 0

    total_forwarded = sum(node.data_forwarded for node in net.nodes.values())

    return {
        'protocol': protocol_name,
        'sent': sent,
        'received': received,
        'delivery_ratio': delivery_ratio,
        'total_forwarded': total_forwarded,
        'overhead': total_forwarded / received if received > 0 else float('inf')
    }


def run_scenario(scenario_name, config):
    """Run both protocols under the same scenario"""
    print(f"\n{'='*80}")
    print(f"SCENARIO: {scenario_name}")
    print(f"{'='*80}")
    print(f"Nodes: {config['num_nodes']}, Area: {config['area_size']}x{config['area_size']}m, "
          f"TX Range: {config['tx_range']}m")
    print(f"Mobility: {config['mobility_model']}, Speed: {config['speed']} m/s")
    print(f"Packets: {config['num_packets']}, Interval: {config['packet_interval']}s, Loss: {config['loss']}")

    results = []

    # Evaluate AODV
    print(f"\n[1/2] Running AODV (Hop-count)...", end=' ', flush=True)
    result_aodv = evaluate_protocol("AODV", AODVNode, config)
    results.append(result_aodv)
    print(f"Delivery: {result_aodv['delivery_ratio']:.1f}%")

    # Evaluate AODV-ETX
    print(f"[2/2] Running AODV-ETX (Link quality)...", end=' ', flush=True)
    result_etx = evaluate_protocol("AODV-ETX", AODVETXNode, config)
    results.append(result_etx)
    print(f"Delivery: {result_etx['delivery_ratio']:.1f}%")

    # Print comparison
    print(f"\n{'Protocol':<20} {'Delivery%':<12} {'Sent':<8} {'Recv':<8} {'Fwd':<8} {'Overhead':<10}")
    print(f"{'-'*80}")
    for r in results:
        overhead_str = f"{r['overhead']:.2f}" if r['overhead'] != float('inf') else "inf"
        print(f"{r['protocol']:<20} {r['delivery_ratio']:<12.2f} "
              f"{r['sent']:<8} {r['received']:<8} "
              f"{r['total_forwarded']:<8} {overhead_str:<10}")

    improvement = results[1]['delivery_ratio'] - results[0]['delivery_ratio']
    print(f"\nDelivery improvement (ETX - AODV): {improvement:+.2f}%")

    return results


if __name__ == '__main__':
    all_results = []

    # Base configuration
    base_config = {
        'num_packets': 50,
        'packet_interval': 0.5,
        'tx_time': 0.1,
        'mobility_interval': 0.5,
        'mobility_model': 'waypoint',
        'seed': 42
    }

    print("\n" + "="*80)
    print("AODV vs AODV-ETX MOBILE EVALUATION")
    print("="*80)

    # Scenario 1: Low mobility, medium density, short range (multi-hop required)
    config1 = base_config.copy()
    config1.update({
        'num_nodes': 10,
        'area_size': 20,
        'tx_range': 4.0,
        'loss': 0.05,
        'speed': 0.5
    })
    results1 = run_scenario("Low Mobility, Multi-hop Network", config1)
    all_results.append(("Scenario 1", results1))

    # Scenario 2: Medium mobility, medium density
    config2 = base_config.copy()
    config2.update({
        'num_nodes': 12,
        'area_size': 20,
        'tx_range': 4.5,
        'loss': 0.08,
        'speed': 1.5
    })
    results2 = run_scenario("Medium Mobility, Medium Density", config2)
    all_results.append(("Scenario 2", results2))

    # Scenario 3: High mobility, dense network
    config3 = base_config.copy()
    config3.update({
        'num_nodes': 15,
        'area_size': 18,
        'tx_range': 4.0,
        'loss': 0.1,
        'speed': 2.5
    })
    results3 = run_scenario("High Mobility, Dense Network", config3)
    all_results.append(("Scenario 3", results3))

    # Scenario 4: Low mobility, sparse network, high loss
    config4 = base_config.copy()
    config4.update({
        'num_nodes': 8,
        'area_size': 25,
        'tx_range': 5.0,
        'loss': 0.15,
        'speed': 0.8
    })
    results4 = run_scenario("Sparse Network, High Loss", config4)
    all_results.append(("Scenario 4", results4))

    # Scenario 5: Very high mobility
    config5 = base_config.copy()
    config5.update({
        'num_nodes': 12,
        'area_size': 20,
        'tx_range': 4.5,
        'loss': 0.05,
        'speed': 3.5
    })
    results5 = run_scenario("Very High Mobility", config5)
    all_results.append(("Scenario 5", results5))

    # Final summary
    print(f"\n{'='*80}")
    print("OVERALL SUMMARY")
    print(f"{'='*80}")
    print(f"\n{'Scenario':<40} {'AODV%':<12} {'ETX%':<12} {'Diff':<12} {'Winner':<15}")
    print(f"{'-'*80}")

    aodv_wins = 0
    etx_wins = 0
    ties = 0

    for scenario_name, results in all_results:
        aodv_delivery = results[0]['delivery_ratio']
        etx_delivery = results[1]['delivery_ratio']
        diff = etx_delivery - aodv_delivery

        if aodv_delivery > etx_delivery:
            winner = "AODV"
            aodv_wins += 1
        elif etx_delivery > aodv_delivery:
            winner = "AODV-ETX"
            etx_wins += 1
        else:
            winner = "Tie"
            ties += 1

        print(f"{scenario_name:<40} {aodv_delivery:<12.2f} {etx_delivery:<12.2f} "
              f"{diff:+<12.2f} {winner:<15}")

    print(f"\n{'='*80}")
    print(f"Results: AODV wins: {aodv_wins}, AODV-ETX wins: {etx_wins}, Ties: {ties}")
    print(f"{'='*80}")

    # Analysis
    print(f"\nKEY OBSERVATIONS:")
    print(f"• In mobile scenarios, routing protocol performance depends on:")
    print(f"  - Network density and connectivity")
    print(f"  - Mobility speed and pattern")
    print(f"  - Link quality and loss rate")
    print(f"• ETX-based routing may select longer but more reliable paths")
    print(f"• Hop-count routing adapts faster to topology changes")
    print(f"• High mobility can make ETX measurements stale")

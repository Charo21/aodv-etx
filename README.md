# AODV-ETX: Enhanced AODV using Expected Transmission Count (ETX) for Link-Quality-Aware Routing

## Overview

This project implements Enhanced AODV using Expected Transmission Count (ETX) for link-quality-aware routing and compares it with AODV routing protocol based on hop-count.

The implementation demonstrates how link-quality metrics can significantly improve packet delivery in wireless ad-hoc networks by avoiding unreliable links that hop-count-based routing may inadvertently select.

## Project Structure

```
PyWiSim/
├── pywisim.py              # Core simulation engine
├── mobility.py             # Mobility models (Random Waypoint, Random Walk)
├── encounter.py            # Encounter detection for mobile scenarios
├── examples/
│   ├── aodv.py                      # AODV implementation
│   ├── aodv_etx.py                  # AODV-ETX implementation
│   ├── aodv_evaluation.py           # Static topology evaluation
│   ├── aodv_mobility_evaluation.py  # Mobile scenario evaluation
│   └── aodv_random_topology.py      # Random static topology evaluation
└── viz/
    ├── aodv_eva_viz.py              # Visualization for static topology
    ├── aodv_rand_eva_viz.py         # Visualization for random topology
    └── aodv_mob_eva_viz.py          # Visualization for mobile scenario
```

## Key Features

- **Realistic Wireless Channel Model**: Distance-dependent packet loss using sigmoidal delivery probability
- **AODV Protocol Implementation**: Complete route discovery (RREQ/RREP) and data forwarding
- **ETX-Based Route Selection**: Link-quality-aware routing for improved reliability
- **Mobility Support**: Random Waypoint and Random Walk mobility models
- **Comprehensive Evaluation**: Static, random, and mobile topology scenarios
- **Visualization Tools**: Publication-ready plots for performance analysis

## Usage

### Run Basic Examples
```bash
# AODV with hop-count
python examples/aodv.py

# AODV-ETX with link quality
python examples/aodv_etx.py
```

### Run Evaluations
```bash
# Static topology comparison (A--B--C linear topology)
python examples/aodv_evaluation.py

# Random static topology evaluation
python examples/aodv_random_topology.py

# Mobile scenario evaluation
python examples/aodv_mobility_evaluation.py
```

### Generate Visualizations
```bash
# Visualize static topology results
python viz/aodv_eva_viz.py

# Visualize random topology results
python viz/aodv_rand_eva_viz.py

# Visualize mobile scenario results
python viz/aodv_mob_eva_viz.py
```

### Wireless Channel Model
```
P_success(d) = (1 - loss) / (1 + exp(4/R * (d - 2*R)))

ETX = 1 / P_success(d)
```

## Evaluation Results

### Evaluation Metrics

**Packet Delivery Ratio (PDR)** is calculated as:
$$
PDR = \frac{\text{Number of packets successfully delivered}}{\text{Number of packets sent}} \times 100\%
$$

PDR measures the reliability of the routing protocol under different network conditions and topologies.
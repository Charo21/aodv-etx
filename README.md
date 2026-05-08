# AODV-ETX Enhanced AODV using Expected Transmission Count (ETX) for link-quality-aware routing

## Overview

This project implements and compares two AODV routing protocol variants:

- **AODV (Hop-count)** - Traditional AODV using minimum hop count
- **AODV-ETX** - Enhanced AODV using Expected Transmission Count (ETX) for link-quality-aware routing

## Project Structure

```
PyWiSim/
├── pywisim.py              # Core simulation engine
├── mobility.py             # Mobility models
├── encounter.py            # Encounter detection
└── examples/
    ├── aodv.py                      # AODV implementation
    ├── aodv_etx.py                  # AODV-ETX implementation
    ├── aodv_evaluation.py           # Static topology evaluation
    ├── aodv_mobility_evaluation.py  # Mobile scenario evaluation
    └── aodv_random_topology.py      # Random static topology evaluation
```

## Key Features

- Distance-dependent packet loss using sigmoidal delivery probability
- Route discovery (RREQ/RREP) and data forwarding
- ETX-based route selection for improved reliability
- Mobility support (Random Waypoint, Random Walk)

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
# Static topology comparison
python examples/aodv_evaluation.py

# Random static topology evaluation, change parameters in the script as needed, like NUM_NODES, TX_RANGE, etc.
python examples/aodv_random_topology.py

# Mobile scenario evaluation
python examples/aodv_mobility_evaluation.py --nodes 10 --packets 50
```

### Wireless Channel Model
```
P_success(d) = (1 - loss) / (1 + exp(4/R * (d - 2*R)))

ETX = 1 / P_success(d)
```

## Evaluation Results

### Evaluation metrics:
Packet Delivery Ratio (PDR) is calculated as:
$$
PDR = \frac{\text{Number of packets successfully delivered}}{\text{Number of packets sent}} \times 100\%
$$

### Static Topology (A--B--C)
| Protocol | Delivery Ratio |
|----------|----------------|
| AODV (Hop-count) | 8% |
| AODV-ETX (Link quality) | 88% |

### Random Static Topology
#### Hops
| Protocol | 10 | 15 | 30 | 50 |
| -------- | -- | -- | -- | -- |
| AODV     | 1  | 1  | 1  | 1  |
| AODV-ETX | 1  | 2  | 1  | 2  |

#### Packet Delivery Ratio
| Protocol | 10  | 15     | 30     | 50  |
| -------- | --- | ------ | ------ | --- |
| AODV     | 94% | 30.00% | 44.00% | 0%  |
| AODV-ETX | 94% | 74.00% | 44.00% | 62% |


### Mobile Scenario
| Protocol | 15 nodes | 30 nodes | 50 nodes |
| -------- | -------- | -------- | -------- |
| AODV     | 80%      | 74%      | 60%      |
| AODV-ETX | 80%      | 92%      | 54%      |


**Conclusion:** AODV-ETX achieves higher PDR by avoiding unreliable links that hop-count-based routing may inadvertently select. Under mobility conditions, however, this advantage diminishes, as ETX estimates computed at route discovery time become stale in dynamic topologies.

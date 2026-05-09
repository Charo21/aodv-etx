import numpy as np
import matplotlib.pyplot as plt

# Load data
data = np.loadtxt('/Users/charo/Documents/School/On_campus/EE 597 Wireless Networks/final_lab/PyWiSim/examples/aodv_evaluation.log', delimiter=',')

aodv = data[:, 0]
aodv_etx = data[:, 1]

# Mean and std
means = [np.mean(aodv), np.mean(aodv_etx)]
stds = [np.std(aodv), np.std(aodv_etx)]

labels = ['AODV', 'AODV-ETX']
x = np.arange(len(labels))

# --- Style settings (to match your image) ---
plt.style.use('seaborn-v0_8-whitegrid')  # light gray grid background

plt.figure(figsize=(6, 4))

# Light green bars with transparency
bars = plt.bar(
    x,
    means,
    yerr=stds,
    capsize=6,
    color='#66cc66',     # soft green
    alpha=0.7,           # transparency like your image
    edgecolor='#66cc66'  # same edge color
)

# Labels and title
plt.xticks(x, labels)
plt.ylabel('Packet Delivery Ratio (%)', fontsize=12)

# Make grid softer (like your image)
plt.grid(axis='y', linestyle='-', alpha=0.3)

# Remove top/right borders for cleaner look
for spine in ['top', 'right']:
    plt.gca().spines[spine].set_visible(False)

# Save figure
plt.savefig('/Users/charo/Documents/School/On_campus/EE 597 Wireless Networks/final_lab/final/media/aodv_designed_comparison.png', dpi=300, bbox_inches='tight')

# plt.show()